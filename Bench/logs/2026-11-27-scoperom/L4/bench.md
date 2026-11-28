# L4: the bench, as the owner reported it

- **2026-11-27, about 19:37:20 UTC:** powered on by the owner after the watcher was waiting (A22).
- **U7:** the second Alliance AS6C62256, swapped in for the Hitachi with the power off. New: never in a circuit before,
  ordered recently. CH3 re-clipped on U7 pin 17, grounded at pin 14. L3 (the 2303's return) was skipped by the owner.
- **U7's markings (owner's photo):** ALLIANCE AS6C62256-55PCN 2625, CU38037B05W1G. The watcher's parts line says
  "markings to follow"; these are they. Against L1's chip: date code 2625 against 2303, lot CU38037B05W1G against
  CU35010B0862G.
- **VCC at TP1–TP2 after power-on:** 5.16 V (owner's meter). PHI2's high level in the first captures read
  5.101–5.124 V.
- **Probe check (agent):** on references 2–6, D5 at U1 and at U7 agree on 61 of 61 cycles before the write cycle's
  fall, and PA0 falls 13.8–14.3 ns after it. References 3–6 match L2's D5 pattern cycle for cycle. Reference 2 differs
  in 7 of the 36 earlier cycles and matches in the last 25 (the reference read itself); L2's first reference differs in
  exactly the same way. Each was its leg's first trigger after power-on, so the likely reason is that the first pass
  follows the reset code's copy loop, not the previous pass's page loop.
- **2026-11-27, 19:39:02 UTC:** the first miss, 23 s into the watch. The alert was silenced by the agent so the watcher
  kept capturing; the 20th miss came at 19:50:21 UTC. Acknowledged at 19:57:19 UTC; the 10 end references were taken
  with the power on.
- **At the evaluation:** VCC 5.16 V at TP1–TP2 (owner's meter); J9 PB0 and PB5 low, PB1–PB4, PB6 and PB7 high (DMM,
  the owner). So this chip misses on D0 and D5. The 19 "other" misses are D0 alone: the ROM gives the other class to a
  miss without D5, and J9 records no other bit.
- **Result:** fail. 20 misses: 1 on D5 (capture 13), 19 on D0.
- **D5 miss (capture 13), R1:** D5 high at U7 (5.16 V) and at U1 (5.17 V) while U7 drives the read; the four earlier
  reads in its window were correct lows. D5 crosses 2.5 V 36.1 ns (U7) and 38.4 ns (U1) after PHI2's rise, as in L1's
  two (37.0–38.1 ns). The D0 misses' reads were of pages where D5 is truly 1, and there D5 crosses 2.5 V at
  27.1–28.1 ns (U7) and 28.3–28.8 ns (U1), all 19.
- **Corrected at L4b (agent, ~20:50 UTC):** this line first said "the wrong 1 comes about 10 ns after a true 1". The
  true 1s it used are the D0 misses' own failing reads, so that was the wrong comparison. The good reads of `$3C` just
  before each D0 miss bring D5's 1 up at 41–43 ns in 104 of 114 reads. 5 come up at 28–29 ns, and 5 show a spike at
  29–30 ns and then the rise at 42. The failing reads move at 28–29 ns, all 19. See L4b/bench.md, *Timing*.
