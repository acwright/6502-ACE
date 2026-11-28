"""RB (CH2, U7 pin 22) against PHI2 (CH1, U2 pin 25), as built: the delay measurement of results 3-6, plus
what those runs didn't keep: the scope settings, every raw trace, and screenshots.

    python3 rbcap.py LABEL [N] [EXPECT]
        writes ../data/rb-LABEL-raw.json, rb-LABEL-read.png, rb-LABEL-persist.png, rb-LABEL-read-2V.png

EXPECT names the U14 chip by its known 2.5 V delay at U2 pin 25 (results 3-6, 2026-11-23): 54AG5VM 5.06 ns,
63ANVHK 7.80 ns, HCT 9.74 ns. The first read captures must land within 1 ns of it, or nothing is saved: the
2026-11-24 capture was labelled for the wrong chip.
"""
import json, statistics as st, sys, time
from rigol import Scope
from raw import single, raw, cross
from grab import png

LABEL = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 40
KNOWN = {"54AG5VM": 5.06, "63ANVHK": 7.80, "HCT": 9.74}
EXPECT = sys.argv[3] if len(sys.argv) > 3 else None
s = Scope(timeout=10)
idn = s.q("*IDN?")

# Every setting explicit, and recorded (the audit: delay.py relied on whatever the scope was left in).
s.w(":STOP")
for ch in (3, 4):
    s.w(f":CHAN{ch}:DISP OFF")
for ch in (1, 2):
    s.w(f":CHAN{ch}:DISP ON"); s.w(f":CHAN{ch}:PROB 10"); s.w(f":CHAN{ch}:COUP DC"); s.w(f":CHAN{ch}:BWL OFF")
    s.w(f":CHAN{ch}:SCAL 1"); s.w(f":CHAN{ch}:OFFS -2.5")
s.w(":ACQ:TYPE NORM"); s.w(":ACQ:MDEP AUTO")
s.w(":TIM:MODE MAIN"); s.w(":TIM:MAIN:SCAL 0.00000001"); s.w(":TIM:MAIN:OFFS 0.00000002")
s.w(":TRIG:MODE EDGE"); s.w(":TRIG:EDG:SOUR CHAN1"); s.w(":TRIG:EDG:SLOP NEG"); s.w(":TRIG:EDG:LEV 2.5")
s.w(":TRIG:COUP DC"); s.w(":TRIG:SWE NORM")
settings = {q: s.q(q) for q in [
    ":CHAN1:SCAL?", ":CHAN1:OFFS?", ":CHAN1:PROB?", ":CHAN2:SCAL?", ":CHAN2:OFFS?", ":CHAN2:PROB?",
    ":TIM:MAIN:SCAL?", ":TIM:MAIN:OFFS?", ":TRIG:EDG:LEV?", ":TRIG:EDG:SLOP?", ":ACQ:SRAT?", ":ACQ:MDEP?"]}

caps, d25, d14, highs, kinds = [], [], [], [], {"read": 0, "other": 0}
shot_done = False
for k in range(N):
    if not single(s):
        continue
    t1, v1 = raw(s, "CHAN1"); t2, v2 = raw(s, "CHAN2")
    f25 = cross(t1, v1, 2.5, False); f14 = cross(t1, v1, 1.4, False)
    if f25 is None or f14 is None:
        continue
    r25 = cross(t2, v2, 2.5, True, after=f25 - 4e-9, before=f25 + 50e-9)
    r14 = cross(t2, v2, 1.4, True, after=f25 - 4e-9, before=f25 + 50e-9)
    high = [v for t, v in zip(t1, v1) if f25 - 40e-9 <= t <= f25 - 10e-9]
    if not high or st.mean(high) < 4.8:
        continue    # VCC not settled: the scope, armed before power-on, caught the first edge at about 4 V
    highs.append(st.mean(high))
    read = r25 is not None and r14 is not None
    kinds["read" if read else "other"] += 1
    if read:
        d25.append((r25 - f25) * 1e9); d14.append((r14 - f14) * 1e9)
    caps.append({"read": read, "t": [round(t * 1e9, 3) for t in t1],
                 "phi2": [round(v, 3) for v in v1], "rb": [round(v, 3) for v in v2],
                 "delay_2v5_ns": None if not read else round((r25 - f25) * 1e9, 3),
                 "delay_1v4_ns": None if not read else round((r14 - f14) * 1e9, 3)})
    if EXPECT and len(d25) == 5:
        got = st.mean(d25)
        if abs(got - KNOWN[EXPECT]) > 1.0:
            near = min(KNOWN, key=lambda c: abs(KNOWN[c] - got))
            s.w(":TRIG:SWE AUTO"); s.w(":RUN")
            sys.exit(f"STOP: RB rises {got:.2f} ns after PHI2 (2.5 V), which is {near}, not {EXPECT} "
                     f"({KNOWN[EXPECT]} ns). Nothing saved.")
        print(f"chip check: {got:.2f} ns at 2.5 V, matches {EXPECT} ({KNOWN[EXPECT]} ns)")
    if read and not shot_done and (EXPECT is None or len(d25) >= 5):   # only once the chip check has passed
        png(s, f"../data/rb-{LABEL}-read.png"); shot_done = True

if len(d25) < 5:
    s.w(":TRIG:SWE AUTO"); s.w(":RUN")
    sys.exit(f"STOP: only {len(d25)} read cycles in {N} tries (is the ACE on, and the probes on?). Nothing saved.")
json.dump({"label": LABEL, "idn": idn, "when_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "probes": "CH1 PHI2 at U2 pin 25, CH2 RB at U7 pin 22 (jumper from U14 pin 8)",
           "settings": settings, "points_per_capture": len(caps[0]["t"]) if caps else 0,
           "captures": caps}, open(f"../data/rb-{LABEL}-raw.json", "w"))

print(idn)
print("settings:", settings)
print(f"captures {len(caps)}: read cycles {kinds['read']}, write or other {kinds['other']}")
for name, x in (("2.5 V", d25), ("1.4 V", d14)):
    if x:
        print(f"  PHI2 fall -> RB rise at {name}: mean {st.mean(x):.2f} ns, min {min(x):.2f}, max {max(x):.2f}, "
              f"sd {st.pstdev(x):.2f}")
if highs:
    print(f"  PHI2 high level before the fall: {st.mean(highs):.3f} V")

# Persistence: many cycles overlaid, read cycles (RB rising) and writes (RB staying high).
s.w(":DISP:GRAD:TIME INF"); s.w(":TRIG:SWE AUTO"); s.w(":RUN"); time.sleep(6)
png(s, f"../data/rb-{LABEL}-persist.png")
s.w(":DISP:GRAD:TIME MIN"); s.w(":DISP:CLE")

# One read cycle at 2 V/div, so neither PHI2's undershoot nor RB's overshoot clips (at 1 V/div both do).
s.w(":STOP")    # single captures don't arm reliably straight from RUN
for ch in (1, 2):
    s.w(f":CHAN{ch}:SCAL 2"); s.w(f":CHAN{ch}:OFFS -2.5")
s.w(":TRIG:SWE NORM")
shot2 = False
for k in range(20):
    if not single(s):
        continue
    t1, v1 = raw(s, "CHAN1"); t2, v2 = raw(s, "CHAN2")
    f25 = cross(t1, v1, 2.5, False)
    if f25 is not None and cross(t2, v2, 2.5, True, after=f25 - 4e-9, before=f25 + 50e-9) is not None:
        png(s, f"../data/rb-{LABEL}-read-2V.png"); shot2 = True
        print(f"  at 2 V/div: PHI2 min {min(v1):.2f} V, RB max {max(v2):.2f} V (probe and ground lead included)")
        break
for ch in (1, 2):
    s.w(f":CHAN{ch}:SCAL 1"); s.w(f":CHAN{ch}:OFFS -2.5")
s.w(":TRIG:SWE AUTO"); s.w(":RUN")
print("saved:", f"rb-{LABEL}-raw.json", f"rb-{LABEL}-read.png" if shot_done else "(no read-cycle screenshot)",
      f"rb-{LABEL}-persist.png", f"rb-{LABEL}-read-2V.png" if shot2 else "(no 2 V/div screenshot)")
