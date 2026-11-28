# L8: the bench, as the owner reported it

- **The change, with the power off:** the second WDC W65C02S6TPG-14 in U1. The owner's photo shows A6F180.2 2349G002,
  the same markings as the first CPU; the owner is sure it's a different chip. The 74HC00 `54AG5VM G4` is back in U14;
  the 2303 stays in U7 (not moved since L6). L7, the return after L6, was skipped (owner): L6 failed, and its D4 bit
  is already on record for the 2303.
- **Two void starts first:** `../L8-VOID-ch3-off/` and `../L8-VOID2-ch3-flat/`. CH3 read flat near 0 V; the owner had
  re-clipped CH2 the first time, then re-clipped CH3, which fixed it.
- **2026-11-27, just before 22:49:40 UTC (the first heartbeat):** powered on by the owner after the watcher was
  waiting (A22). The watcher was started detached this time, so the agent reads its log rather than getting a
  notice when it ends.
- **VCC at TP1–TP2 after power-on:** 5.16 V (owner's meter).
- **Probe check (agent):** D5 at U1 and at U7 agree on 61 of 61 cycles in references 1–4; references 2–4 match L2's
  D5 pattern cycle for cycle; PA0 falls 13.9–14.3 ns after the strobe's write cycle.
- **2026-11-27, 22:51:31 UTC:** the first miss (capture 11), 36 s into the watch: "other" class, so not D5. The agent
  silenced the alert at 22:51:40 UTC; the watcher keeps capturing until 20 misses or 23:50:55 UTC (60 minutes).
- **Capture 11 on D5 (a correct 1 here):** D5 is 1 at the read (5.15 V at U1, 5.17 V at U7) and on the six earlier
  reads of `$3C`. The earlier reads bring it up at 41 ns (U1) / 40 ns (U7) after PHI2's rise; the failing read at
  28 / 27 ns. The loop code's `$BF` comes up at 27–28 / 25 ns throughout.
- **2026-11-27, 22:51:55 UTC: a D5 miss (capture 13), R1.** D5 is high at U7 (5.16 V) and at U1 (5.17 V) while U7
  drives the read, where the four earlier reads of `$3C` read a correct 0. The wrong 1 crosses 2.5 V at 35.5 ns (U7)
  and 37.7 ns (U1) after PHI2's rise, as in L1 (37.0–38.1) and L4 (36.1 / 38.4).
- **23:50:56 UTC:** the 60-minute limit, with 18 misses captured. Acknowledged at 23:53:05 UTC; the 10 end references
  were taken with the power on.
- **At the evaluation:** VCC 5.16 V at TP1–TP2 (owner's meter); J9 PB4 and PB5 low (DMM, the owner).
- **Result:** fail, so the second W65C02S doesn't stop it (A21). 18 misses: 12 on D5, 6 on D4 alone.
- **The 12 D5 misses, R1 in each:** D5 high at both pins at PHI2's fall (5.15–5.19 V). The wrong 1 crosses 2.5 V at
  37.2–37.9 ns after PHI2's rise at U1, and 33.8–38.4 ns at U7 (three with a brief dip and recovery by 38.5 ns).
- **The 6 D4 misses, on D5 (correct there):** the failing read's D5 rises at 27–28 ns at both pins. The 36 good reads
  of `$3C` before them rise once at the RAM's pin, at 39–40 ns. At the CPU's pin, 20 rise at 40–41 ns. The other 16
  first cross 2.5 V at 28–29 ns, drop back below it, and rise again at 40–41 ns: a "fall-back", as named in
  `RAM-DATASHEETS.md`.
  - **Corrected 2026-11-28 ~00:40 UTC:** this line first said "16 at 28–29 ns and 20 at 40–41 ns", from the CPU pin's
    first crossing alone.
