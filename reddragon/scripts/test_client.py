#!/usr/bin/env python3
"""Small telnet test client for Reddragon."""
import re
import socket
import sys
import time

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b.")

def strip_iac(data, sock):
    out = bytearray()
    i = 0
    while i < len(data):
        if data[i] == 255 and i + 1 < len(data):
            c = data[i + 1]
            if c in (251, 252, 253, 254) and i + 2 < len(data):
                opt = data[i + 2]
                if c == 253:
                    sock.sendall(bytes([255, 252, opt]))
                elif c == 251:
                    sock.sendall(bytes([255, 254, opt]))
                i += 3
                continue
            if c == 250:
                j = data.find(bytes([255, 240]), i)
                i = len(data) if j < 0 else j + 2
                continue
            i += 2
            continue
        out.append(data[i])
        i += 1
    return bytes(out)

def read(sock, quiet=1.0, maxt=8):
    buf = b""
    start = time.time()
    last = time.time()
    sock.settimeout(0.25)
    while time.time() - start < maxt:
        try:
            d = sock.recv(8192)
            if not d:
                break
            buf += strip_iac(d, sock)
            last = time.time()
        except socket.timeout:
            if buf and time.time() - last > quiet:
                break
    return ANSI.sub("", buf.decode("utf-8", "replace")).replace("\r", "")

def main():
    host = sys.argv[1]
    port = int(sys.argv[2])
    cmds = sys.argv[3:]
    s = socket.create_connection((host, port), timeout=15)
    print(read(s, quiet=1.5, maxt=10))
    for cmd in cmds:
        s.sendall((cmd + "\r\n").encode())
        print(">>> " + cmd)
        print(read(s))
    s.close()

if __name__ == "__main__":
    main()
