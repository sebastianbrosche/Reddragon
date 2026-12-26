import socket, sys, time
sys.path.insert(0, "/workspace/reddragon/scripts")
from test_client import read
s = socket.create_connection(("127.0.0.1", 4000), timeout=15)
print(read(s, quiet=1.5, maxt=10))
def send(cmd, wait):
    s.sendall((cmd + "\r\n").encode())
    print(">>> " + cmd)
    print(read(s, quiet=wait, maxt=wait + 1))
for cmd, wait in [("autopilot reset", 1.0), ("autopilot", 6.5), ("pp", 6.5), ("pp", 6.5), ("pp", 1.0), ("look", 1.0)]:
    send(cmd, wait)
s.close()
