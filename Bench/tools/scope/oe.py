"""The RAM's /OE (CH2) around PHI2's fall (CH1), one-wire fix: how high does /OE spike while it should stay low?"""
import json, statistics as st, sys, time
from rigol import Scope
from raw import single, raw, cross
from grab import png
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
s = Scope(timeout=10)
s.w(":CHAN1:DISP ON"); s.w(":CHAN2:DISP ON"); s.w(":CHAN3:DISP OFF")
s.w(":CHAN1:SCAL 1"); s.w(":CHAN1:OFFS -2.5"); s.w(":CHAN2:SCAL 0.5"); s.w(":CHAN2:OFFS -1.5")
s.w(":TRIG:EDG:SOUR CHAN1"); s.w(":TRIG:EDG:SLOP NEG"); s.w(":TRIG:EDG:LEV 2.5"); s.w(":TRIG:SWE NORM")
s.w(":TIM:MAIN:SCAL 0.00000001"); s.w(":TIM:MAIN:OFFS 0.00000002")
low, rise, rows = [], [], []
for k in range(N):
    if not single(s): continue
    t1, v1 = raw(s, "CHAN1"); t2, v2 = raw(s, "CHAN2")
    f = cross(t1, v1, 2.5, False)
    if f is None: continue
    win = [(t - f) * 1e9 for t in t2]
    seg = [(w, v) for w, v in zip(win, v2) if -10 <= w <= 40]
    late = [v for w, v in zip(win, v2) if 55 <= w <= 70]
    if not seg or not late: continue
    peak_w, peak = max(seg, key=lambda x: x[1])
    rec = {"peak_V": round(peak, 3), "peak_ns": round(peak_w, 1), "late_V": round(st.mean(late), 3)}
    rows.append(rec)
    (rise if rec["late_V"] > 2.0 else low).append(rec)
json.dump(rows, open("../data/oe-one-wire-fix-54AG5VM.json", "w"))
print(f"captures {len(rows)}: /OE stays low {len(low)}, /OE turns off (write follows) {len(rise)}")
if low:
    p = sorted(r["peak_V"] for r in low)
    print(f"  stays low: peak V min {p[0]:.2f}, median {p[len(p)//2]:.2f}, max {p[-1]:.2f}; "
          f"peaks over 0.8 V: {sum(x > 0.8 for x in p)}, over 1.4 V: {sum(x > 1.4 for x in p)}")
    print("  timing of the peaks (ns after PHI2 falls):", sorted(r["peak_ns"] for r in low)[:5], "...", sorted(r["peak_ns"] for r in low)[-5:])
    print("  baseline /OE level 55-70 ns:", round(st.mean(r["late_V"] for r in low), 3))
s.w(":DISP:GRAD:TIME INF"); s.w(":TRIG:SWE AUTO"); s.w(":RUN"); time.sleep(6)
png(s, "../data/oe-one-wire-fix-54AG5VM-persist.png")
s.w(":DISP:GRAD:TIME MIN"); s.w(":DISP:CLE")
