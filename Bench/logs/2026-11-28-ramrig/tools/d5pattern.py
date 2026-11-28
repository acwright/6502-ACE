#!/usr/bin/env python3
"""Bench check step 3 (RAMRIG.md): D5's pattern in reference captures, cycle by cycle, against SCOPEROM L2's.
For each capture: PHI2 falls from CH1 (2.5 V), D5 at CH2 (the CPU end) and CH3 (the RAM) averaged 30-10 ns before each
fall, read as 1 above 1.4 V. Cycles are numbered from the write cycle whose PHI2 fall drops PA0 (index 0; negative
before it). Prints each capture's string over a common span and compares it with the reference set's majority."""
import base64, glob, json, sys, os
from collections import Counter

def volts(b, pre):
    xinc, xorg, xref, yinc, yorg, yref = pre[4], pre[5], pre[6], pre[7], pre[8], pre[9]
    return [(i - xref) * xinc + xorg for i in range(len(b))], [(x - yorg - yref) * yinc for x in b]

def falls(t, v):
    out, last = [], None
    for i in range(1, len(v)):
        if v[i-1] > 2.5 >= v[i]:
            f = t[i-1] + (2.5 - v[i-1]) / (v[i] - v[i-1]) * (t[i] - t[i-1])
            if last is None or f - last > 100e-9: out.append(f); last = f
    return out

def lvl(t, v, f):
    dt = t[1] - t[0]; i0 = int(round((f - 30e-9 - t[0]) / dt)); i1 = int(round((f - 10e-9 - t[0]) / dt))
    xs = v[max(0, i0):i1+1]; return sum(xs) / len(xs) if xs else None

def pattern(path):
    d = json.load(open(path)); ch = d["channels"]
    tv = {k: volts(base64.b64decode(ch[k]["bytes_b64"]), ch[k]["preamble"]) for k in ("CH1", "CH2", "CH3")}
    fl = falls(*tv["CH1"]); w = d["write_phi2_fall"]
    k0 = min(range(len(fl)), key=lambda k: abs(fl[k] - w))
    cpu = {k - k0: lvl(*tv["CH2"], fl[k]) for k in range(len(fl))}
    ram = {k - k0: lvl(*tv["CH3"], fl[k]) for k in range(len(fl))}
    return d, cpu, ram

def bits(m, lo, hi):
    return "".join("." if m.get(k) is None else ("1" if m[k] > 1.4 else "0") for k in range(lo, hi + 1))

if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2]); sets = sys.argv[3:]
    allp = {}
    for s in sets:
        for p in sorted(glob.glob(os.path.join(s, "*-ref*.json"))):
            d, cpu, ram = pattern(p)
            if d.get("class") != "ref": continue
            allp[p] = (bits(cpu, lo, hi), bits(ram, lo, hi), d.get("n"), d.get("leg"))
    maj = "".join(Counter(v[0][i] for v in allp.values()).most_common(1)[0][0] for i in range(hi - lo + 1))
    print(f"span {lo}..{hi} ({hi-lo+1} cycles), majority of {len(allp)} refs (CPU end):\n  {maj}")
    for p, (c, r, n, leg) in allp.items():
        diff = sum(1 for a, b in zip(c, maj) if a != b and a != "." and b != ".")
        agree = sum(1 for a, b in zip(c, r) if a == b and a != ".")
        print(f"{leg:>4} #{n:<3} cpu-vs-majority diffs {diff:3d}  cpu==ram {agree}/{hi-lo+1}  {os.path.basename(p)}")
