import sys, json, statistics as st
from rigol import Scope
from raw import single, raw, cross
def run(n=80, label=""):
    s = Scope(timeout=10)
    s.w(":TRIG:SWE NORM")
    d = {"2.5": [], "1.4": []}; reads = others = 0
    for k in range(n):
        if not single(s): continue
        t1, v1 = raw(s, "CHAN1"); t2, v2 = raw(s, "CHAN2")
        f = {L: cross(t1, v1, float(L), False) for L in d}
        if f["2.5"] is None: continue
        r = {L: cross(t2, v2, float(L), True, after=f["2.5"] - 4e-9, before=f["2.5"] + 50e-9) for L in d}
        if r["2.5"] is None or r["1.4"] is None: others += 1; continue
        reads += 1
        for L in d: d[L].append((r[L] - f[L]) * 1e9)
    s.w(":TRIG:SWE AUTO"); s.w(":RUN")
    print(f"[{label}] read cycles {reads}, write or other cycles {others}")
    for L, x in d.items():
        if x: print(f"  PHI2 fall -> RB rise at {L} V: mean {st.mean(x):.2f} ns, min {min(x):.2f}, max {max(x):.2f}, sd {st.pstdev(x):.2f}")
    json.dump(d, open(f"delay-{label or 'run'}.json", "w"))
if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 80, sys.argv[2] if len(sys.argv) > 2 else "")
