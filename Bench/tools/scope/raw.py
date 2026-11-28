import time
def single(s, timeout=3):
    s.w(":SING"); t0 = time.time()
    while time.time() - t0 < timeout:
        if s.q(":TRIG:STAT?") == "STOP": return True
        time.sleep(0.05)
    return False
def raw(s, src):
    s.w(f":WAV:SOUR {src}"); s.w(":WAV:MODE RAW"); s.w(":WAV:FORM BYTE")
    pre = [float(x) for x in s.q(":WAV:PRE?").split(",")]
    pts, xinc, xorg, xref, yinc, yorg, yref = int(pre[2]), pre[4], pre[5], pre[6], pre[7], pre[8], pre[9]
    s.w(":WAV:STAR 1"); s.w(f":WAV:STOP {pts}")
    s.w(":WAV:DATA?")
    h = b""
    while len(h) < 11: h += s.s.recv(11 - len(h))
    n = int(h[2:11]); b = b""
    while len(b) < n + 1: b += s.s.recv(65536)
    v = [(x - yorg - yref) * yinc for x in b[:n]]
    t = [(i - xref) * xinc + xorg for i in range(n)]
    return t, v
def cross(t, v, level, rising, after=None, before=None):
    for i in range(1, len(v)):
        if after is not None and t[i] < after: continue
        if before is not None and t[i] > before: break
        a, b = v[i-1], v[i]
        if (rising and a < level <= b) or (not rising and a > level >= b):
            return t[i-1] + (level - a) / (b - a) * (t[i] - t[i-1])
    return None
