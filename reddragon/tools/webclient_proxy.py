#!/usr/bin/env python3
"""
Unified HTTP + WebSocket reverse proxy for HOLM Evennia webclient.

Listens on 127.0.0.1:4080 (configurable via HOLM_PROXY_HOST / HOLM_PROXY_PORT):
  - GET /             -> 302 redirect to /webclient/
  - GET /healthz      -> 200 ok
  - /ws (or WS upgrade) -> raw bidirectional TCP/WebSocket proxy to 127.0.0.1:4002
  - /webclient/       -> HTTP proxy to 127.0.0.1:4001 with dynamic wss://<host>/ws rewrite
                         and mobile viewport/input ergonomics
  - everything else   -> HTTP proxy to 127.0.0.1:4001
"""

import asyncio
import logging
import os
import re
import signal
import sys

LISTEN_HOST = os.environ.get("HOLM_PROXY_HOST", "127.0.0.1")
LISTEN_PORT = int(os.environ.get("HOLM_PROXY_PORT", "4080"))
WEB_HOST = os.environ.get("HOLM_WEB_HOST", "127.0.0.1")
WEB_PORT = int(os.environ.get("HOLM_WEB_PORT", "4001"))
WS_HOST = os.environ.get("HOLM_WS_HOST", "127.0.0.1")
WS_PORT = int(os.environ.get("HOLM_WS_PORT", "4002"))

MAX_HEADER_BYTES = 65536
BUF_SIZE = 65536

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [holm-proxy] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("holm-proxy")

WSURL_LITERAL = 'var wsurl = "ws://" + this.location.hostname + ":4002";'
WSURL_PATTERN = re.compile(r'var\s+wsurl\s*=\s*"ws://"\s*\+\s*this\.location\.hostname\s*\+\s*":4002"\s*;')
WSURL_REPLACEMENT = (
    'var wsurl = (this.location.protocol === "https:" ? "wss://" : "ws://")'
    ' + this.location.host + "/ws";'
)

MOBILE_STYLE_SNIPPET = """
<style id="holm-mobile-fix">
  html, body {
    height: 100dvh;
    max-height: 100dvh;
    overflow: hidden;
    overscroll-behavior: none;
  }
  #clientwrapper {
    height: 100dvh;
    max-height: 100dvh;
  }
  #inputfield {
    font-size: 16px !important;
    line-height: 1.35;
  }
  #inputsend {
    min-width: 44px;
    min-height: 44px;
    touch-action: manipulation;
  }
</style>
</head>"""


async def read_http_head(reader: asyncio.StreamReader):
    buf = bytearray()
    while True:
        chunk = await reader.read(4096)
        if not chunk:
            return None, b""
        buf.extend(chunk)
        idx = buf.find(b"\r\n\r\n")
        if idx != -1:
            return bytes(buf[:idx]), bytes(buf[idx + 4:])
        if len(buf) > MAX_HEADER_BYTES:
            raise ValueError("HTTP headers exceed maximum size")


def parse_request_head(raw_head: bytes):
    lines = raw_head.decode("iso-8859-1").split("\r\n")
    if not lines:
        raise ValueError("Empty request")
    parts = lines[0].split(" ", 2)
    if len(parts) != 3:
        raise ValueError(f"Malformed request line: {lines[0]!r}")
    method, target, version = parts
    headers = []
    header_map = {}
    for line in lines[1:]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k_s = k.strip()
        v_s = v.strip()
        headers.append((k_s, v_s))
        header_map[k_s.lower()] = v_s
    return method, target, version, headers, header_map


def decode_chunked(data: bytes) -> bytes:
    out = bytearray()
    pos = 0
    n = len(data)
    while pos < n:
        line_end = data.find(b"\r\n", pos)
        if line_end == -1:
            break
        size_str = data[pos:line_end].split(b";", 1)[0].strip()
        if not size_str:
            break
        chunk_size = int(size_str, 16)
        pos = line_end + 2
        if chunk_size == 0:
            break
        out.extend(data[pos:pos + chunk_size])
        pos += chunk_size + 2
    return bytes(out)


async def pipe_stream(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        while True:
            data = await reader.read(BUF_SIZE)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except (ConnectionResetError, BrokenPipeError, asyncio.CancelledError, OSError):
        pass
    finally:
        try:
            if not writer.is_closing():
                writer.write_eof()
        except Exception:
            pass


async def proxy_websocket(
    method: str,
    target: str,
    version: str,
    headers: list,
    extra_bytes: bytes,
    client_reader: asyncio.StreamReader,
    client_writer: asyncio.StreamWriter,
):
    # Strip /ws prefix so Evennia's WebSocket server receives /
    if target.startswith("/ws"):
        rest = target[3:]
        if not rest or rest.startswith("?"):
            up_target = "/" + rest
        elif rest.startswith("/"):
            up_target = rest
        else:
            up_target = "/" + rest
    else:
        up_target = target

    up_reader, up_writer = await asyncio.open_connection(WS_HOST, WS_PORT)
    try:
        out_lines = [f"{method} {up_target} {version}"]
        for k, v in headers:
            if k.lower() == "host":
                out_lines.append(f"Host: {WS_HOST}:{WS_PORT}")
            else:
                out_lines.append(f"{k}: {v}")
        head_bytes = ("\r\n".join(out_lines) + "\r\n\r\n").encode("iso-8859-1")
        up_writer.write(head_bytes)
        if extra_bytes:
            up_writer.write(extra_bytes)
        await up_writer.drain()

        await asyncio.gather(
            pipe_stream(client_reader, up_writer),
            pipe_stream(up_reader, client_writer),
            return_exceptions=True,
        )
    finally:
        try:
            up_writer.close()
            await up_writer.wait_closed()
        except Exception:
            pass


async def proxy_http(
    method: str,
    target: str,
    version: str,
    headers: list,
    header_map: dict,
    extra_bytes: bytes,
    client_reader: asyncio.StreamReader,
    client_writer: asyncio.StreamWriter,
):
    path_only = target.split("?", 1)[0]
    is_webclient_page = path_only in ("/webclient", "/webclient/") and method.upper() in ("GET", "HEAD")

    # Read full request body if Content-Length is specified
    body = bytearray(extra_bytes)
    cl_raw = header_map.get("content-length")
    if cl_raw is not None:
        try:
            cl = int(cl_raw)
        except ValueError:
            cl = 0
        while len(body) < cl:
            chunk = await client_reader.read(min(BUF_SIZE, cl - len(body)))
            if not chunk:
                break
            body.extend(chunk)

    up_reader, up_writer = await asyncio.open_connection(WEB_HOST, WEB_PORT)
    try:
        out_lines = [f"{method} {target} HTTP/1.1"]
        for k, v in headers:
            kl = k.lower()
            if kl == "host":
                out_lines.append(f"Host: {WEB_HOST}:{WEB_PORT}")
            elif kl == "connection":
                continue
            elif kl == "accept-encoding" and is_webclient_page:
                continue
            else:
                out_lines.append(f"{k}: {v}")
        if is_webclient_page:
            out_lines.append("Accept-Encoding: identity")
        out_lines.append("Connection: close")

        up_writer.write(("\r\n".join(out_lines) + "\r\n\r\n").encode("iso-8859-1"))
        if body:
            up_writer.write(bytes(body))
        await up_writer.drain()

        if not is_webclient_page:
            while True:
                chunk = await up_reader.read(BUF_SIZE)
                if not chunk:
                    break
                client_writer.write(chunk)
                await client_writer.drain()
            return

        # For /webclient/ HTML, buffer and rewrite wsurl + mobile CSS
        raw_resp = bytearray()
        while True:
            chunk = await up_reader.read(BUF_SIZE)
            if not chunk:
                break
            raw_resp.extend(chunk)

        sep = raw_resp.find(b"\r\n\r\n")
        if sep == -1:
            client_writer.write(bytes(raw_resp))
            await client_writer.drain()
            return

        resp_head = bytes(raw_resp[:sep]).decode("iso-8859-1")
        resp_body = bytes(raw_resp[sep + 4:])
        resp_lines = resp_head.split("\r\n")
        status_line = resp_lines[0]
        resp_headers = []
        is_chunked = False
        is_html = False
        for line in resp_lines[1:]:
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            kl = k.strip().lower()
            vs = v.strip()
            if kl == "transfer-encoding" and "chunked" in vs.lower():
                is_chunked = True
                continue
            if kl == "content-type" and "text/html" in vs.lower():
                is_html = True
            if kl in ("content-length", "connection"):
                continue
            resp_headers.append((k.strip(), vs))

        if is_chunked:
            resp_body = decode_chunked(resp_body)

        if is_html and method.upper() == "GET":
            html = resp_body.decode("utf-8", errors="replace")
            html = WSURL_PATTERN.sub(WSURL_REPLACEMENT, html)
            if "</head>" in html and "holm-mobile-fix" not in html:
                html = html.replace("</head>", MOBILE_STYLE_SNIPPET, 1)
            resp_body = html.encode("utf-8")

        final_lines = [status_line]
        for k, v in resp_headers:
            final_lines.append(f"{k}: {v}")
        final_lines.append(f"Content-Length: {len(resp_body)}")
        final_lines.append("Connection: close")

        client_writer.write(("\r\n".join(final_lines) + "\r\n\r\n").encode("iso-8859-1"))
        if method.upper() != "HEAD":
            client_writer.write(resp_body)
        await client_writer.drain()
    finally:
        try:
            up_writer.close()
            await up_writer.wait_closed()
        except Exception:
            pass


async def handle_client(client_reader: asyncio.StreamReader, client_writer: asyncio.StreamWriter):
    try:
        raw_head, extra = await asyncio.wait_for(read_http_head(client_reader), timeout=30.0)
        if raw_head is None:
            return
        method, target, version, headers, header_map = parse_request_head(raw_head)
        path_only = target.split("?", 1)[0]

        if path_only == "/" and method.upper() in ("GET", "HEAD"):
            resp = (
                "HTTP/1.1 302 Found\r\n"
                "Location: /webclient/\r\n"
                "Content-Length: 0\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
            client_writer.write(resp)
            await client_writer.drain()
            return

        if path_only == "/healthz":
            resp = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/plain\r\n"
                "Content-Length: 2\r\n"
                "Connection: close\r\n\r\n"
                "ok"
            ).encode("ascii")
            client_writer.write(resp)
            await client_writer.drain()
            return

        is_ws = (
            header_map.get("upgrade", "").lower() == "websocket"
            or path_only == "/ws"
            or path_only.startswith("/ws/")
        )
        if is_ws:
            await proxy_websocket(method, target, version, headers, extra, client_reader, client_writer)
        else:
            await proxy_http(method, target, version, headers, header_map, extra, client_reader, client_writer)
    except (asyncio.TimeoutError, ConnectionResetError, BrokenPipeError, ValueError):
        pass
    except Exception as exc:
        log.warning("Proxy error: %s", exc)
        try:
            err = (
                "HTTP/1.1 502 Bad Gateway\r\n"
                "Content-Type: text/plain\r\n"
                "Content-Length: 11\r\n"
                "Connection: close\r\n\r\n"
                "Bad Gateway"
            ).encode("ascii")
            client_writer.write(err)
            await client_writer.drain()
        except Exception:
            pass
    finally:
        try:
            client_writer.close()
            await client_writer.wait_closed()
        except Exception:
            pass


async def main():
    server = await asyncio.start_server(handle_client, LISTEN_HOST, LISTEN_PORT)
    addrs = ", ".join(str(sock.getsockname()) for sock in server.sockets)
    log.info("Listening on %s (web -> %s:%s, ws -> %s:%s)", addrs, WEB_HOST, WEB_PORT, WS_HOST, WS_PORT)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    async with server:
        await stop_event.wait()
    log.info("Shutting down.")


if __name__ == "__main__":
    asyncio.run(main())
