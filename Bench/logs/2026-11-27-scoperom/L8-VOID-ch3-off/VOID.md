# L8, first start: void (CH3 off D5)

- **2026-11-27 22:44:15 UTC:** watcher started; the owner powered on (VCC 5.16 V); heartbeat and the start references
  came normally.
- **Probe check (agent):** CH2 (D5 at U1 pin 28) matches L2's D5 pattern cycle for cycle on references 2–6, so the
  loop runs and the second CPU reads the bus correctly. CH3 (D5 at U7 pin 17) is flat at 0.00–0.10 V in every cycle
  (it agreed 61 of 61 with CH2 in L6), so CPU and RAM "agree" on only the 37 cycles where D5 is 0. CH3 isn't on D5:
  its clip or its ground came off, or it moved to another pin, while U14 and U1 were changed.
- **The agent stopped the watcher** at 22:46:01 UTC, 15 s into the watch for misses, with no miss captured. To fix with the power off: CH3 back on U7 pin 17, its ground at U7 pin 14.
