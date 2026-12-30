#!/usr/bin/env python3
"""
Persistent outbound WebSocket uplink from the HOLM host to the Cloudflare
Worker Durable Object (https://holm.hotrock.no/_uplink).

Zero external dependencies (pure Python 3 stdlib asyncio + ssl).
Multiplexes:
  - HTTP requests -> local webclient_proxy.py (127.0.0.1:4080)
  - Concurrent player WebSocket sessions -> 127.0.0.1:4080/ws -> Evennia (4002)
"""

import asyncio
import base64
import json
import logging
import os
import signal
import ssl
import struct
import sys

PUBLIC_HOST = os.environ.get("HOLM_PUBLIC_HOST", "holm.hotrock.no")
PUBLIC_PORT = int(os.environ.get("HOLM_PUBLIC_PORT", "443"))
UPLINK_PATH = os.environ.get("HOLM_UPLINK_PATH", "/_uplink")
SECRET_FILE = os.environ.get("HOLM_UPLINK_SECRET_FILE", "/workspace/reddragon/.secrets/holm_uplink_secret")

PROXY_HOST = os.environ.get("HOLM_PROXY_HOST", "127.0.0.1")
PROXY_PORT = int(os.environ.get("HOLM_PROXY_PORT", "4080"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [holm-uplink] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("holm-uplink")


class AsyncWSClient:
    """Minimal RFC 6455 async WebSocket client (supports TLS and plain TCP)."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer
        self._write_lock = asyncio.Lock()
        self.closed = False

    @classmethod
    async def connect(cls, host: str, port: int, path: str, use_tls: bool, extra_headers: dict | None = None):
        ssl_ctx = ssl.create_default_context() if use_tls else None
        reader, writer = await asyncio.open_connection(
            host, port, ssl=ssl_ctx, server_hostname=host if use_tls else None
        )
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        lines = [
            f"GET {path} HTTP/1.1",
            f"Host: {host}" if port in (80, 443) else f"Host: {host}:{port}",
            "Upgrade: websocket",
            "Connection: Upgrade",
            f"Sec-WebSocket-Key: {key}",
            "Sec-WebSocket-Version: 13",
        ]
        for k, v in (extra_headers or {}).items():
            lines.append(f"{k}: {v}")
        lines.append("")
        lines.append("")
        writer.write("\r\n".join(lines).encode("iso-8859-1"))
        await writer.drain()

        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = await reader.read(4096)
            if not chunk:
                writer.close()
                raise ConnectionError("EOF during WebSocket handshake")
            buf.extend(chunk)
            if len(buf) > 65536:
                writer.close()
                raise ConnectionError("Oversized handshake response")

        head_end = buf.find(b"\r\n\r\n")
        status_line = bytes(buf[:head_end]).split(b"\r\n", 1)[0].decode("iso-8859-1", errors="replace")
        if "101" not in status_line:
            writer.close()
            raise ConnectionError(f"WebSocket handshake rejected: {status_line}")

        extra = bytes(buf[head_end + 4:])
        client = cls(reader, writer)
        if extra:
            reader._buffer = bytearray(extra) + reader._buffer
        return client

    async def _send_frame(self, opcode: int, payload: bytes):
        if self.closed:
            return
        mask_key = os.urandom(4)
        header = bytearray([0x80 | opcode])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        async with self._write_lock:
            if self.closed:
                return
            self.writer.write(bytes(header) + masked)
            await self.writer.drain()

    async def send_text(self, text: str):
        await self._send_frame(0x1, text.encode("utf-8"))

    async def send_pong(self, payload: bytes):
        await self._send_frame(0xA, payload)

    async def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            await self._send_frame(0x8, b"")
        except Exception:
            pass
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except Exception:
            pass

    async def recv_text(self) -> str | None:
        fragments = bytearray()
        frag_opcode = None
        while True:
            try:
                head = await self.reader.readexactly(2)
            except (asyncio.IncompleteReadError, ConnectionResetError, OSError):
                return None
            b1, b2 = head[0], head[1]
            fin = bool(b1 & 0x80)
            opcode = b1 & 0x0F
            masked = bool(b2 & 0x80)
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", await self.reader.readexactly(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", await self.reader.readexactly(8))[0]
            mask_key = await self.reader.readexactly(4) if masked else None
            payload = await self.reader.readexactly(length) if length else b""
            if masked and mask_key:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))

            if opcode == 0x8:  # close
                return None
            if opcode == 0x9:  # ping
                await self.send_pong(payload)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode in (0x1, 0x2):
                if fin:
                    return payload.decode("utf-8", errors="replace")
                frag_opcode = opcode
                fragments = bytearray(payload)
            elif opcode == 0x0 and frag_opcode is not None:
                fragments.extend(payload)
                if fin:
                    return bytes(fragments).decode("utf-8", errors="replace")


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


async def local_http_request(method: str, path: str, headers: dict, body: bytes):
    reader, writer = await asyncio.open_connection(PROXY_HOST, PROXY_PORT)
    try:
        lines = [f"{method} {path} HTTP/1.1", f"Host: {PROXY_HOST}:{PROXY_PORT}"]
        for k, v in headers.items():
            kl = k.lower()
            if kl in ("host", "connection", "content-length", "accept-encoding"):
                continue
            lines.append(f"{k}: {v}")
        lines.append("Accept-Encoding: identity")
        if body:
            lines.append(f"Content-Length: {len(body)}")
        lines.append("Connection: close")
        writer.write(("\r\n".join(lines) + "\r\n\r\n").encode("iso-8859-1"))
        if body:
            writer.write(body)
        await writer.drain()

        raw = bytearray()
        while True:
            chunk = await reader.read(65536)
            if not chunk:
                break
            raw.extend(chunk)
    finally:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass

    sep = raw.find(b"\r\n\r\n")
    if sep == -1:
        return 502, [["content-type", "text/plain"]], b"Bad Gateway"
    head_lines = bytes(raw[:sep]).decode("iso-8859-1").split("\r\n")
    body_bytes = bytes(raw[sep + 4:])
    parts = head_lines[0].split(" ", 2)
    status = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 502
    resp_headers = []
    is_chunked = False
    for line in head_lines[1:]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        ks, vs = k.strip(), v.strip()
        if ks.lower() == "transfer-encoding" and "chunked" in vs.lower():
            is_chunked = True
            continue
        if ks.lower() in ("connection", "content-length"):
            continue
        resp_headers.append([ks, vs])
    if is_chunked:
        body_bytes = decode_chunked(body_bytes)
    return status, resp_headers, body_bytes


class UplinkDaemon:
    def __init__(self, secret: str):
        self.secret = secret
        self.stop_event = asyncio.Event()

    async def run(self):
        while not self.stop_event.is_set():
            try:
                await self._run_once()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                log.warning("Uplink disconnected: %s. Reconnecting in 2s...", exc)
            if not self.stop_event.is_set():
                try:
                    await asyncio.wait_for(self.stop_event.wait(), timeout=2.0)
                except asyncio.TimeoutError:
                    pass

    async def _run_once(self):
        log.info("Connecting uplink to wss://%s%s ...", PUBLIC_HOST, UPLINK_PATH)
        uplink = await AsyncWSClient.connect(
            PUBLIC_HOST,
            PUBLIC_PORT,
            UPLINK_PATH,
            use_tls=True,
            extra_headers={"Authorization": f"Bearer {self.secret}"},
        )
        log.info("Uplink connected to https://%s", PUBLIC_HOST)

        ws_sessions: dict[str, AsyncWSClient] = {}
        bg_tasks: set[asyncio.Task] = set()

        async def keepalive():
            while not uplink.closed and not self.stop_event.is_set():
                await asyncio.sleep(20)
                if not uplink.closed:
                    try:
                        await asyncio.wait_for(uplink.send_text(json.dumps({"t": "ping"})), timeout=10.0)
                    except Exception as exc:
                        log.warning("Keepalive ping failed: %s; closing uplink", exc)
                        await uplink.close()
                        break

        async def handle_http(msg: dict):
            req_id = msg["id"]
            try:
                body = base64.b64decode(msg.get("body_b64") or "")
                status, headers, resp_body = await local_http_request(
                    msg.get("method", "GET"),
                    msg.get("path", "/"),
                    msg.get("headers") or {},
                    body,
                )
                await uplink.send_text(json.dumps({
                    "t": "http_res",
                    "id": req_id,
                    "status": status,
                    "headers": headers,
                    "body_b64": base64.b64encode(resp_body).decode("ascii"),
                }))
            except Exception as exc:
                log.warning("HTTP proxy error for %s: %s", msg.get("path"), exc)
                await uplink.send_text(json.dumps({
                    "t": "http_res",
                    "id": req_id,
                    "status": 502,
                    "headers": [["content-type", "text/plain"]],
                    "body_b64": base64.b64encode(b"Bad Gateway").decode("ascii"),
                }))

        async def handle_ws_open(msg: dict):
            sid = msg["sid"]
            path = msg.get("path", "/ws")
            fwd_headers = {}
            for k, v in (msg.get("headers") or {}).items():
                if k.lower() in ("cookie", "sec-websocket-protocol", "user-agent"):
                    fwd_headers[k] = v
            try:
                local_ws = await AsyncWSClient.connect(
                    PROXY_HOST, PROXY_PORT, path, use_tls=False, extra_headers=fwd_headers
                )
                ws_sessions[sid] = local_ws
                while True:
                    text = await local_ws.recv_text()
                    if text is None:
                        break
                    await uplink.send_text(json.dumps({"t": "ws_msg", "sid": sid, "data": text}))
            except Exception as exc:
                log.debug("Local WS session %s ended: %s", sid, exc)
            finally:
                old = ws_sessions.pop(sid, None)
                if old:
                    await old.close()
                try:
                    await uplink.send_text(json.dumps({"t": "ws_close", "sid": sid}))
                except Exception:
                    pass

        ka_task = asyncio.create_task(keepalive())
        try:
            while not self.stop_event.is_set():
                try:
                    raw = await asyncio.wait_for(uplink.recv_text(), timeout=45.0)
                except asyncio.TimeoutError:
                    log.warning("Uplink read timeout (45s with no pong/traffic); reconnecting...")
                    break
                if raw is None:
                    break
                try:
                    msg = json.loads(raw)
                except Exception:
                    continue
                t = msg.get("t")
                if t == "pong":
                    continue
                if t == "http_req":
                    task = asyncio.create_task(handle_http(msg))
                    bg_tasks.add(task)
                    task.add_done_callback(bg_tasks.discard)
                elif t == "ws_open":
                    task = asyncio.create_task(handle_ws_open(msg))
                    bg_tasks.add(task)
                    task.add_done_callback(bg_tasks.discard)
                elif t == "ws_msg":
                    sid = msg.get("sid")
                    local_ws = ws_sessions.get(sid)
                    if local_ws:
                        try:
                            await local_ws.send_text(msg.get("data", ""))
                        except Exception:
                            pass
                elif t == "ws_close":
                    sid = msg.get("sid")
                    local_ws = ws_sessions.pop(sid, None)
                    if local_ws:
                        await local_ws.close()
        finally:
            ka_task.cancel()
            for task in list(bg_tasks):
                task.cancel()
            for local_ws in list(ws_sessions.values()):
                await local_ws.close()
            await uplink.close()


async def main():
    if not os.path.exists(SECRET_FILE):
        log.error("Missing uplink secret file: %s", SECRET_FILE)
        sys.exit(1)
    with open(SECRET_FILE, "r") as f:
        secret = f.read().strip()
    if not secret:
        log.error("Empty uplink secret file: %s", SECRET_FILE)
        sys.exit(1)

    daemon = UplinkDaemon(secret)
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, daemon.stop_event.set)
        except NotImplementedError:
            pass
    await daemon.run()


if __name__ == "__main__":
    asyncio.run(main())
