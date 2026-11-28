#!/usr/bin/env python3
"""probecheck.py: check the SCOPEROM probes before a leg (SCOPEROM.md, *The scope: one setup for every leg*).

    python3 probecheck.py [--out DIR] [--host 192.168.0.168]

Takes a few captures triggered on PHI2 (CH1) falling and checks:
  CH1  PHI2 at U1 pin 37: a clean square wave, its period and its high level;
  CH2  D5 at U1 pin 28 and CH3 D5 at U7 pin 17: the same net, so their logic levels just before each PHI2 fall agree,
       and they change from cycle to cycle (a probe off its pin reads a flat line or disagrees);
  CH4  PA0 at J10 pin 4: high and steady under the BIOS (the ATmega idles it with a pull-up); under the scope ROM, its
       low pulses (the heartbeat) show here only when one falls inside the window.
Saves a screenshot and the numbers in DIR (default: the scratch folder build/probecheck/), and leaves the scope running.
"""
import argparse, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scope"))
from rigol import Scope
from raw import single, raw, cross
from grab import png


def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", default=os.path.join(HERE, "build", "probecheck"))
    p.add_argument("--host", default="192.168.0.168"); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    s = Scope(host=a.host, timeout=10)
    s.w(":STOP")
    for ch, scale in ((1, 1), (2, 1), (3, 1), (4, 2)):
        s.w(f":CHAN{ch}:DISP ON"); s.w(f":CHAN{ch}:PROB 10"); s.w(f":CHAN{ch}:COUP DC"); s.w(f":CHAN{ch}:BWL OFF")
        s.w(f":CHAN{ch}:SCAL {scale}"); s.w(f":CHAN{ch}:OFFS -2.5")
    s.w(":TIM:DEL:ENAB OFF"); s.w(":TIM:MODE MAIN"); s.w(":TIM:MAIN:SCAL 5e-07"); s.w(":TIM:MAIN:OFFS 0")
    s.w(":TRIG:MODE EDGE"); s.w(":TRIG:EDG:SOUR CHAN1"); s.w(":TRIG:EDG:SLOP NEG"); s.w(":TRIG:EDG:LEV 2.5")
    s.w(":TRIG:COUP DC"); s.w(":TRIG:SWE AUTO"); s.w(":RUN"); time.sleep(0.5); s.w(":ACQ:MDEP 30000"); time.sleep(0.5)
    s.w(":TRIG:SWE NORM")
    res = []
    for k in range(5):
        if not single(s, timeout=3):
            res.append({"capture": k, "error": "no PHI2 trigger in 3 s"}); continue
        tv = {ch: raw(s, f"CHAN{ch}") for ch in (1, 2, 3, 4)}
        t1, v1 = tv[1]
        falls = []
        last = None
        for i in range(1, len(v1)):
            if v1[i - 1] > 2.5 >= v1[i]:
                f = t1[i - 1] + (2.5 - v1[i - 1]) / (v1[i] - v1[i - 1]) * (t1[i] - t1[i - 1])
                if last is None or f - last > 100e-9:       # one fall per edge, past the ringing
                    falls.append(f); last = f
        per = [b - a2 for a2, b in zip(falls, falls[1:])]
        highs = [v for v in v1 if v > 3.0]
        def level(ch, t):
            tt, vv = tv[ch]
            xs = [v for x, v in zip(tt, vv) if t - 30e-9 <= x <= t - 10e-9]
            return sum(xs) / len(xs) if xs else None
        d2 = [level(2, f) for f in falls]; d3 = [level(3, f) for f in falls]
        pairs = [(x, y) for x, y in zip(d2, d3) if x is not None and y is not None]
        agree = sum(1 for x, y in pairs if (x > 1.4) == (y > 1.4))
        ones = sum(1 for x, _ in pairs if x > 1.4)
        v4 = tv[4][1]
        res.append({"capture": k, "phi2_falls": len(falls),
                    "phi2_period_ns": round(sum(per) / len(per) * 1e9, 1) if per else None,
                    "phi2_high_v": round(sum(highs) / len(highs), 3) if highs else None,
                    "d5_cycles": len(pairs), "d5_cpu_ram_agree": agree, "d5_cycles_high": ones,
                    "pa0_min_v": round(min(v4), 2), "pa0_max_v": round(max(v4), 2)})
    png(s, os.path.join(a.out, "probecheck.png"))
    s.w(":TRIG:SWE AUTO"); s.w(":RUN")
    json.dump(res, open(os.path.join(a.out, "probecheck.json"), "w"), indent=1)
    for r in res:
        print(r)


if __name__ == "__main__":
    main()
