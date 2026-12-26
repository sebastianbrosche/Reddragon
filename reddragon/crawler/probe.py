import socket, time, sys, re

IAC=255
def strip_telnet(data, sock):
    out=bytearray(); i=0
    while i < len(data):
        b=data[i]
        if b==IAC and i+1 < len(data):
            c=data[i+1]
            if c in (251,252,253,254) and i+2 < len(data):
                opt=data[i+2]
                # refuse everything
                if c==253: sock.sendall(bytes([IAC,252,opt]))
                elif c==251: sock.sendall(bytes([IAC,254,opt]))
                i+=3; continue
            if c==250:
                j=data.find(bytes([IAC,240]), i)
                i = len(data) if j<0 else j+2; continue
            i+=2; continue
        out.append(b); i+=1
    return bytes(out)

ANSI=re.compile(rb'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07|\x1b.')
def clean(b): return ANSI.sub(b'', b).decode('utf-8','replace')

def read_quiet(s, quiet=1.5, maxt=20):
    buf=b''; last=time.time(); start=time.time()
    s.settimeout(0.3)
    while time.time()-start < maxt:
        try:
            d=s.recv(8192)
            if not d: break
            buf += strip_telnet(d, s); last=time.time()
        except socket.timeout:
            if buf and time.time()-last > quiet: break
    return clean(buf)

s=socket.create_connection(("islandsofmyth.org",3000),timeout=15)
log=[]
log.append(read_quiet(s))
for cmd in sys.argv[1:]:
    s.sendall((cmd+"\r\n").encode())
    log.append("\n>>> "+cmd+"\n"+read_quiet(s))
s.close()
print("".join(log))
