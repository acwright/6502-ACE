"""Catch short /OE pulses (CH2 high then low again within 60 ns of PHI2 falling) and save their traces."""
import json, sys
from rigol import Scope
from raw import single, raw, cross
N = int(sys.argv[1]) if len(sys.argv) > 1 else 150
s = Scope(timeout=10)
s.w(":TRIG:SWE NORM"); s.w(":TIM:MAIN:SCAL 0.00000002"); s.w(":TIM:MAIN:OFFS 0.00000006")
caught, n = [], 0
for k in range(N):
    if not single(s): continue
    t1, v1 = raw(s, "CHAN1"); t2, v2 = raw(s, "CHAN2")
    f = cross(t1, v1, 2.5, False)
    if f is None: continue
    n += 1
    tr = [((t - f) * 1e9, a, b) for t, a, b in zip(t1, v1, v2)]
    seg = [x for x in tr if -10 <= x[0] <= 40]
    late = [x[2] for x in tr if 70 <= x[0] <= 100]
    if seg and late and max(x[2] for x in seg) > 2.0 and max(late) < 1.0:
        up = cross(t2, v2, 1.4, True, after=f - 5e-9)
        down = cross(t2, v2, 1.4, False, after=up) if up else None
        caught.append({"up_ns": round((up - f) * 1e9, 1) if up else None,
                       "down_ns": round((down - f) * 1e9, 1) if down else None,
                       "trace": [(round(a, 1), round(b, 2), round(c, 2)) for a, b, c in tr if -20 <= a <= 120]})
json.dump(caught, open("../data/oe-pulses-54AG5VM.json", "w"))
print(f"captures {n}, short /OE pulses {len(caught)}")
for c in caught[:8]:
    print(f"  /OE above 1.4 V from {c['up_ns']} to {c['down_ns']} ns after PHI2 falls")
if caught:
    print("first one, every 4 ns (t ns, PHI2 V, /OE V):")
    for row in caught[0]["trace"][::2]: print("  ", row)
s.w(":TRIG:SWE AUTO"); s.w(":RUN")
