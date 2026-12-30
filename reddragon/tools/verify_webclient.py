#!/usr/bin/env python3
"""End-to-end HTTPS + WSS verifier for HOLM webclient (uses playbot_sable only)."""

import base64
import json
import os
import socket
import ssl
import struct
import sys
import time
import urllib.request

HOST = sys.argv[1] if len(sys.argv) > 1 else "holm.hotrock.no"
PORT = 443
PATH = "/ws?webcheck_sess&webcheck_cuid&python_e2e"


def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("socket closed")
        buf.extend(chunk)
    return bytes(buf)


def send_ws_text(sock, text):
    payload = text.encode("utf-8")
    mask_key = os.urandom(4)
    header = bytearray([0x81])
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
    sock.sendall(bytes(header) + masked)


def recv_ws_frame(sock):
    b1, b2 = recv_exact(sock, 2)
    opcode = b1 & 0x0F
    masked = bool(b2 & 0x80)
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack("!H", recv_exact(sock, 2))[0]
    elif length == 127:
        length = struct.unpack("!Q", recv_exact(sock, 8))[0]
    mask_key = recv_exact(sock, 4) if masked else None
    payload = recv_exact(sock, length)
    if masked:
        payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
    return opcode, payload


def drain_messages(sock, wait_sec=2.5):
    sock.settimeout(0.5)
    texts = []
    end = time.time() + wait_sec
    while time.time() < end:
        try:
            op, payload = recv_ws_frame(sock)
            if op == 1:
                try:
                    msg = json.loads(payload.decode("utf-8", errors="replace"))
                    if isinstance(msg, list) and len(msg) >= 2 and msg[0] == "text":
                        for item in msg[1]:
                            texts.append(str(item))
                except Exception:
                    texts.append(payload.decode("utf-8", errors="replace"))
            elif op == 9:
                mask_key = os.urandom(4)
                masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
                sock.sendall(bytes([0x8A, 0x80 | len(payload)]) + mask_key + masked)
            elif op == 8:
                break
        except socket.timeout:
            continue
    return texts


def main():
    with open("/tmp/.playbot_pass", "r") as f:
        pw = f.read().strip()

    ctx = ssl.create_default_context()
    raw_sock = socket.create_connection((HOST, PORT), timeout=15)
    sock = ctx.wrap_socket(raw_sock, server_hostname=HOST)

    key = base64.b64encode(os.urandom(16)).decode("ascii")
    lines = [
        f"GET {PATH} HTTP/1.1",
        f"Host: {HOST}",
        "Upgrade: websocket",
        "Connection: Upgrade",
        f"Sec-WebSocket-Key: {key}",
        "Sec-WebSocket-Version: 13",
        f"Origin: https://{HOST}",
        "",
        "",
    ]
    sock.sendall("\r\n".join(lines).encode("ascii"))

    resp_buf = bytearray()
    while b"\r\n\r\n" not in resp_buf:
        chunk = sock.recv(4096)
        if not chunk:
            break
        resp_buf.extend(chunk)
    status_line = resp_buf.split(b"\r\n", 1)[0].decode("ascii", errors="replace")
    print("WS HANDSHAKE:", status_line)
    if "101" not in status_line:
        print("FULL HANDSHAKE:", resp_buf.decode("utf-8", errors="replace")[:500])
        sys.exit(1)

    banner = drain_messages(sock, 2.0)
    print("BANNER FRAMES:", len(banner))
    print("BANNER EXCERPT:", " ".join(banner)[:240].replace("\n", " "))

    send_ws_text(sock, json.dumps(["text", [f"connect playbot_sable {pw}"], {}]))
    login_msgs = drain_messages(sock, 3.0)
    print("LOGIN FRAMES:", len(login_msgs))
    print("LOGIN EXCERPT:", " ".join(login_msgs)[:260].replace("\n", " "))

    send_ws_text(sock, json.dumps(["text", ["look"], {}]))
    look_msgs = drain_messages(sock, 2.5)
    print("LOOK FRAMES:", len(look_msgs))
    print("LOOK EXCERPT:", " ".join(look_msgs)[:260].replace("\n", " "))

    send_ws_text(sock, json.dumps(["text", ["who"], {}]))
    who_msgs = drain_messages(sock, 2.5)
    print("WHO FRAMES:", len(who_msgs))
    print("WHO EXCERPT:", " ".join(who_msgs)[:260].replace("\n", " "))

    sock.sendall(bytes([0x88, 0x80]) + os.urandom(4))
    sock.close()
    print("WSS E2E OK")


if __name__ == "__main__":
    main()
