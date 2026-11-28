# L1: a first look at the two misses (agent, 2026-11-27 ~17:55 UTC)

Captures 20 (17:47:00Z) and 21 (17:47:28Z) are both probed-bit (D5) misses: PA0 low for 49.54 µs (99.07 cycles).

**Alignment:** D5 at the CPU, cycle by cycle from 34 cycles before the page-byte read to PA0's write, follows the
program's bus bytes in every cycle but the page-byte read itself. That includes the two earlier reads of `$3C` in the
window. After the pulse, the reads of `$3C` 11, 27 and 43 cycles after PA0 rises match the program too.

**At the page-byte read (cycle 0):**
- D5 is 5.2 V at U7 pin 17 and at U1 pin 28 in the 30–10 ns before PHI2 falls, in both captures. It's a full logic
  high: the RAM was driving 1 while PHI2 was high.
- Cycle +1 (the ROM read through the pointer) has D5 = 1, which fits the wrong page `P | $20`. Cycle +5 (`Ident,x`,
  the right page P) has D5 = 0, so P's D5 is 0.

**The same location read correctly on either side:**
- The reads of `$3C` at −32 and −16 cycles, and at +11, +27 and +43 cycles after PA0 rises, read D5 = 0, about 0 V
  at both pins.
- Nothing writes `$3C` between them: the loop writes it only at a page's start.
- So the stored byte was right before and after, and one read gave a wrong 1.

**When the wrong 1 appears within the cycle** (2.5 V crossings, from PHI2's rise):
- The wrong 1 in cycle 0: U7 +38.1 / U1 +37.3 ns (capture 20); U7 +37.3 / U1 +37.0 ns (capture 21).
- A true 1 read from RAM (`$BF`, the operand of `cmp`, cycles −12 and −28): U7 +26.0 to +26.6 ns, U1 +27.5 to
  +28.1 ns.
- The wrong 1 comes up about 10–11 ns after a true 1, at the point the RAM's output turns on, and stays up through
  PHI2's fall.

**Readings (SCOPEROM.md, fixed before the leg):**
- **R1 holds in both captures.** At U7's pin, D5 is high while U7 drives the page byte, and it's high at U1's pin too.
  On the earlier good reads it's low. The wrong value comes out of the RAM chip.
- **R2 (a rise after the RAM lets go) and R3 (the pins disagree) don't fit:** the bit is already high before PHI2
  falls, and the pins agree.

**Read since:**
- **J9:** only PB5 was low, so every miss in L1 flipped D5 alone.
- **VCC at the evaluation:** 5.14 V, against 5.13 V after power-on.

**Not known:** which page byte failed. The scope shows only D5.

These are two captures 28 s apart, possibly one burst.

**The alert:** silenced by killing `alert.sh` at the owner's return, ~17:52Z. The watcher keeps capturing misses and
checking the heartbeat. It won't sound again during this leg, since the alert counts as started.

## Correction (agent, 2026-11-27 ~20:50 UTC, after L4 and L4b)

**"The wrong 1 comes up about 10–11 ns after a true 1" compared the wrong reads.** The true 1s above are reads of the
loop code (`$BF`, `cmp`'s operand), and those come up at 26–28 ns in every capture of every leg. A failing read should
be compared with the good reads of the same byte, `$3C`, just before it. In L1 those read D5 = 0, so L1 alone can't
make that comparison; L4 and L4b can. See L4b/bench.md, *Timing*. In short: on the second Alliance, the good reads of
`$3C` just before a miss mostly bring their 1s up at 41–43 ns, and the failing read moves at 27–29 ns. The wrong 1
here, at 37–38 ns, is earlier than those good reads, not later. The readings R1 and "R2/R3 don't fit" stand.
