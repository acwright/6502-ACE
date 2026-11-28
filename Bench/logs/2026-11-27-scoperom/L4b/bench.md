# L4b: the bench, as the owner reported it

L4 again, with the same chips, but CH2 and CH3 moved from D5 to D0. Agreed at L4's evaluation (2026-11-27), because
19 of L4's 20 misses were on D0 (J9 PB0) and none of them could be seen on the scope.

- **The probes, moved with the power off:** CH2 on D0 at U1 pin 33, CH3 on D0 at U7 pin 11. The grounds, CH1 (PHI2 at
  U1 pin 37) and CH4 (PA0 at J10 pin 4) are unchanged. The watcher's summary still says "D5", but in this leg it means
  D0.
- **2026-11-27, just before 20:08:30 UTC (the first heartbeat):** powered on by the owner after the watcher was
  waiting (A22).
- **VCC at TP1–TP2 after power-on:** 5.16 V (owner's meter).
- **Probe check (agent):** D0 at U1 and at U7 agree on 61 of 61 cycles before the reference strobe's write cycle in
  references 1–4. On references 2–4, all 61 cycles match D0 of the bytes the loop puts on the bus: the last two
  Read iterations of page $FE, then `inx`, `cpx #$FF`, `bne Page`, `bra Pass`, the Pass code and the reference
  read of $C0. The same byte list gives L2's D5 pattern cycle for cycle. D1 would differ, for instance at the
  `$FE` reads, so the probes are on D0. Reference 1 was the first pass after power-on, which follows the reset
  code, not the page loop, as in L2 and L4.
- **Reading a D0 miss:** every byte of a page holds that page's number. So the earlier reads in a miss's window, at
  16-cycle steps, are reads of the same value, and they show the correct D0. A miss that reads high where they read
  low is a wrong 1; the reverse is a wrong 0.

## Misses so far

- **Capture 17, 20:39:22 UTC** (the first, 29.6 min into the watch) and **capture 19, 20:42:27 UTC:** both "other"
  class, so D0 (J9 in L4 had only PB0 besides PB5). The alert was silenced by the agent at 20:40:41 UTC; the watcher
  keeps capturing.
- **Both are wrong 0s.** The earlier reads of `$3C` in each window read D0 = 1, about 5.17 V at both pins. The
  failing read has D0 about 0 V at U1 and 0.06 V at U7 just before PHI2 falls.

## Timing (2.5 V crossings, ns after PHI2's rise, U1 / U7)

| Read | When D0 or D5 moves |
|---|---|
| RAM loop code (`$BF`, `$DD`, `$B1`...): every capture, every leg on an Alliance | rise at 26–30 |
| `$3C` in the reference captures (page `$FE`), L1 and L4 | D5 rise at 25–28 |
| `$3C`, the good reads just before a miss (L4, D5, 19 windows) | rise at 41–43 in 104 of 114; 28–29 in 5; a spike at 29–30, then the rise at 42, in 5 |
| `$3C`, the good reads just before a miss (L4b, D0, 2 windows) | rise at 40.7–42 in 12 of 12 |
| `$3C`, the failing read, D5 correct (L4's 19 D0 misses) | rise at 27–29, 19 of 19 |
| `$3C`, the failing read, D0 wrong 0 (L4b, 2) | rise at 28, then fall at 35–36 / 33, then low through PHI2's fall |
| `$3C`, the failing read, D5 wrong 1 (L1 ×2, L4 ×1) | rise at 37–38 / 36–38 |
| L6 (the 2303 with the 74HCT00): `$3C`, the good reads before a miss and the failing read, D5 correct (1 window) | rise at 27–28, all 7 |
| L8 (the 2303, the 74HC00, the second CPU): `$3C`, the good reads before a miss, D5 (6 windows) | at the RAM's pin, rise at 39–40, 36 of 36. At the CPU's pin, rise at 40–41, but 16 first cross at 28–29 and drop back (a fall-back) |
| L8: `$3C`, the failing read, D5 correct (6 D4 misses) | rise at 27–28, 6 of 6 |
| L8: `$3C`, the failing read, D5 wrong 1 (12) | rise at 37.2–37.9 (U1) / 33.8–38.4 (U7) |

**Read plainly:** on every failing read so far, the probed line moves by 38 ns. On the good reads of `$3C` just before
a miss, a 1 mostly comes up at 41–43 ns (116 of 126). Where the failing read's bit is right, it comes up at 28 ns and
stays. Where it's wrong, D0 comes up at 28 ns and drops back at
33–36 ns, and D5 comes up at 36–38 ns. The early timing alone doesn't make a miss: it shows on 10 of 114 good reads
too, and on every `$3C` read in the reference captures. No cause is claimed. **Added at L6:** the 41–43 ns good reads are the second Alliance's (L4, L4b, with the 74HC00). In L6, with the 2303 and the 74HCT00, the good reads before a miss came up at 27–28 ns, the same as the failing read's correct D5. **Added at L8, corrected 2026-11-28:** with the 2303, the 74HC00 and the second CPU, the good reads before a miss came up at 39–40 ns at the RAM's pin, 36 of 36. At the CPU's pin, 16 of them first crossed 2.5 V at 28–29 ns and dropped back before the rise at 40–41 ns; the first version of this note counted those as early reads. The failing reads' correct D5 came up at 27–28 ns at both pins, 6 of 6. Checked at both pins, L4's figures stand: 104 late, 5 early at both pins, and 5 with a spike at the CPU's pin. The early timing on the failing read holds in every leg so far. The good reads before a miss were late in L4 and L8 (both with the 74HC00) and early in L6 (the 74HCT00), and the reference captures' `$3C` reads were early in every leg. This corrects "about 10 ns after a true 1"
in L1/first-look.md and L4/bench.md, which compared against reads of the loop code.

## The end

- **Ended by the owner at 21:18:37 UTC,** 69 minutes into the watch, with 2 misses (captures 17 and 19). The watcher's
  limit then sounded only for a leg with no miss, so nothing sounded at 60 minutes. The owner ruled at this end that
  every leg ends at 60 minutes, misses or not; 20 misses can end it sooner. `watch.py` changed to match.
- **At the evaluation:** VCC 5.16 V at TP1–TP2 (owner's meter); J9 only PB0 low (DMM, the owner). Both misses were D0
  alone, and no D5 miss happened in this leg.
- **Result:** fail. 2 misses, both D0 wrong 0s; see *Timing* above.
