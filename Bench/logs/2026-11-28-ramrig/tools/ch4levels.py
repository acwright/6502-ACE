#!/usr/bin/env python3
"""Diagnosis only: trigger on PHI2 (CH1) falling, then for each cycle read CH4 at the middle of PHI2-high (fall - 125 ns)
and of PHI2-low (fall + 125 ns). Prints the counts of high/low in each half, a sample of the first 24 cycles, and
saves the numbers and a screenshot to OUT."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "scope"))
from rigol import Scope
from raw import single, raw
from grab import png
host, out, label = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
s = Scope(host=host, timeout=10); s.w(":STOP")
for ch, scale in ((1, 1), (2, 1), (3, 1), (4, 2)):
    s.w(f":CHAN{ch}:DISP ON"); s.w(f":CHAN{ch}:PROB 10"); s.w(f":CHAN{ch}:COUP DC"); s.w(f":CHAN{ch}:BWL OFF")
    s.w(f":CHAN{ch}:SCAL {scale}"); s.w(f":CHAN{ch}:OFFS -2.5")
s.w(":TIM:DEL:ENAB OFF"); s.w(":TIM:MODE MAIN"); s.w(":TIM:MAIN:SCAL 5e-07"); s.w(":TIM:MAIN:OFFS 0")
s.w(":TRIG:MODE EDGE"); s.w(":TRIG:EDG:SOUR CHAN1"); s.w(":TRIG:EDG:SLOP NEG"); s.w(":TRIG:EDG:LEV 2.5")
s.w(":TRIG:COUP DC"); s.w(":TRIG:SWE AUTO"); s.w(":RUN"); time.sleep(0.5); s.w(":ACQ:MDEP 30000"); time.sleep(0.5)
s.w(":TRIG:SWE NORM")
res = []
for k in range(3):
    if not single(s, timeout=3):
        res.append({"capture": k, "error": "no trigger"}); continue
    t1, v1 = raw(s, "CHAN1"); t4, v4 = raw(s, "CHAN4")
    falls, last = [], None
    for i in range(1, len(v1)):
        if v1[i-1] > 2.5 >= v1[i]:
            f = t1[i-1]
            if last is None or f - last > 100e-9: falls.append(f); last = f
    rises, last = [], None
    for i in range(1, len(v1)):
        if v1[i-1] < 2.5 <= v1[i]:
            r = t1[i-1]
            if last is None or r - last > 100e-9: rises.append(r); last = r
    hi_ns = [ (f - max(r for r in rises if r < f)) * 1e9 for f in falls if any(r < f for r in rises)]
    dt = t4[1] - t4[0]
    def lv(t):
        i = int(round((t - t4[0]) / dt)); xs = v4[max(0, i-5):i+6]; return sum(xs)/len(xs) if xs else None
    hi = [lv(f - 125e-9) for f in falls]; lo = [lv(f + 125e-9) for f in falls]
    seq = "".join(("H" if a > 2.5 else ("L" if a < 1.0 else "?")) + ("H" if b > 2.5 else ("L" if b < 1.0 else "?")) + " "
                  for a, b in list(zip(hi, lo))[:24] if a is not None and b is not None)
    r = {"capture": k, "label": label, "cycles": len(falls),
         "phi2_high_ns_mean": round(sum(hi_ns)/len(hi_ns), 1) if hi_ns else None,
         "phi2_high_ns_range": [round(min(hi_ns), 1), round(max(hi_ns), 1)] if hi_ns else None,
         "ch4_during_phi2_high": {"H": sum(1 for a in hi if a and a > 2.5), "L": sum(1 for a in hi if a is not None and a < 1.0)},
         "ch4_during_phi2_low": {"H": sum(1 for a in lo if a and a > 2.5), "L": sum(1 for a in lo if a is not None and a < 1.0)},
         "ch4_min_max": [round(min(v4), 2), round(max(v4), 2)],
         "first24 (PHI2-high,PHI2-low)": seq}
    res.append(r); print(r)
png(s, os.path.join(out, f"{label}.png")); s.w(":TRIG:SWE AUTO"); s.w(":RUN")
json.dump(res, open(os.path.join(out, f"{label}.json"), "w"), indent=1)
