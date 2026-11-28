import sys, statistics as st
from rigol import Scope
def check(s, ch):
    s.w(":STOP")
    v, dt = s.wave(f"CHAN{ch}")
    s.w(":RUN")
    lo, hi = min(v), max(v); mid = (lo + hi) / 2
    edges = [(i, v[i] > mid) for i in range(1, len(v)) if (v[i-1] > mid) != (v[i] > mid)]
    hp = int(round(500e-6 / dt))
    early, late = {True: [], False: []}, {True: [], False: []}
    for i, rising in edges:
        seg = v[i + 3:i + hp - 5]
        if len(seg) < hp - 20: continue
        early[rising].append(st.mean(seg[:20])); late[rising].append(st.mean(seg[-60:]))
    out = {}
    for r, name in ((True, "HIGH"), (False, "LOW")):
        e, l = st.mean(early[r]), st.mean(late[r]); out[name] = (e, l, e - l)
    amp = out["HIGH"][1] - out["LOW"][1]
    print(f"CH{ch}: high {out['HIGH'][1]:.3f} V, low {out['LOW'][1]:+.3f} V, step {amp:.3f} V; "
          f"after rise {out['HIGH'][2]*1000:+.0f} mV ({out['HIGH'][2]/amp*100:+.1f}%), "
          f"after fall {out['LOW'][2]*1000:+.0f} mV ({out['LOW'][2]/amp*100:+.1f}%)")
s = Scope()
for ch in map(int, sys.argv[1:]): check(s, ch)
