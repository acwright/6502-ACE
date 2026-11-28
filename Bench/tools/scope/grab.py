from rigol import Scope
def png(s, path):
    s.w(":DISP:DATA? ON,OFF,PNG")
    h = b""
    while len(h) < 2: h += s.s.recv(2 - len(h))
    nd = int(h[1:2])
    while len(h) < 2 + nd: h += s.s.recv(2 + nd - len(h))
    n = int(h[2:2 + nd]); b = b""
    while len(b) < n: b += s.s.recv(65536)
    open(path, "wb").write(b[:n])
