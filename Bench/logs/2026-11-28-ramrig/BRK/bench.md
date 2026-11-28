# BRK: the rig on the ACE's brick, as the owner reported it

**The change from T1:** the supply. The breadboard's rails come from the ACE's own brick, not the Mega's 5V header.
The Mega stays on its own regulator, and the Mega's GND stays on the − rail, so the two share a ground. Everything
else is T1's. One run, with no A/B/A (owner's ruling after T1, RAMRIG.md *Rulings*).

**The wiring (owner, power off):**
- Removed: Mega 5V → + rail.
- Kept: Mega GND → − rail.
- Added: brick + (centre) → + rail, brick − (sleeve) → − rail, through a barrel jack with screw terminals.
- Polarity checked with the meter before the leads went on the rails.

**The rig:**
- **The RAM:** the Alliance AS6C62256, 2625, lot CU38037B05W1G, the second Alliance.
- **The 74HC00:** TI SN74HC00N `54AG5VM G4`, the ACE's U14, borrowed.
- **The Mega:** the normal build `546ff8ad…`, on its own regulator (the 9 V adapter, USB for the status lines).
- **VCC:** 5.20 V on the breadboard (owner, at power-on). On the ACE the brick gave 5.14–5.19 V at TP1–TP2.

**The probes:** as in T1. CH1 PHI2 at 74HC00 pin 10; CH2 D5 at the Mega's A5; CH3 D5 at RAM pin 17; CH4 PA0's
stand-in at D51.

**The reading, fixed before the run:** a fail means the RAM fails on the rig on the ACE's brick. Clean means only "not
seen on the rig on the brick" (A21). What follows a fail is the owner's to decide then.

**The start:**
- The owner powered on and said "ready", with 5.20 V on the breadboard.
- `riglog.py` (60 minutes, `--dump`) opened the port at 16:31:36.9 UTC. The banner `RR normal start v1.0` came at
  16:31:37.8, which is where the rig's count starts.
- The watcher started about 5 s later: `watch.py BRK --freq 2 --host 192.168.0.163`, SCOPEROM's defaults (60 minutes,
  20 misses, references every 5 minutes, 10 at each end).

## The first references (agent)

- **Classes:** all 10 (16:31:55–16:33:10 UTC) were classed `ref`, at a pulse of 15.01 cycles. The first was the
  heartbeat, so the watcher reports 9 start references, as in BC. PHI2 was high at 5.01 V (4.97 V in capture 7),
  against 5.07 V in T1. CH1 is at 74HC00 pin 10, which the Mega drives. The watcher went to miss mode at 16:33:11.
- **D5's pattern (`../tools/d5pattern.py`):** at the CPU end (CH2), all 10 match the majority of SCOPEROM L2's, T1's
  and these references, with no difference.
  - CH2 and CH3 agree in 190 of 196 cycles in nine of them, as in T1.
  - Capture 7 holds only the last 48 cycles of the span (its first PHI2 falls aren't in the record). CH2 and CH3 agree
    in all 48. The tool counts the missing cycles as disagreements, so it reports 48/196.
- **The first status line** (16:32:37.9): `n=464 r=14966784 sb=00 sc=00 j9=FF ... c=0`.

## During the run (agent)

- **Empty captures:** 3 s after each heartbeat reference (16:38, 16:43, 16:48 UTC), the watcher's next read gave 0
  points (captures 12, 14 and 16). T1 had one such read; SCOPEROM's watcher had them in L1, L2 and L4. The rig's
  status lines for those minutes show `c=0` and no new sticky bit, so no miss went unrecorded.
- **Later empty reads:** capture 18 at 16:53:23 was empty too, after the 16:53 heartbeat. From 16:58 on, no heartbeat
  was followed by an empty read. Four in all (12, 14, 16, 18); the rig's lines show `c=0` for every one of those minutes.

## The result: clean, "not seen on the rig on the brick"

- **The rig's record (`riglog.log`):**
  - 60 status lines (16:32:37.9–17:30:42.3 UTC), every one whole, each with `d=0`, `f=-`, `sb=00`, `sc=00` and
    `j9=FF`.
  - The pauses (`t=`) were 910–990 µs.
  - At 17:31:37.1 riglog asked for a line and the dump:
    `RR normal n=27801 r=896749056 sb=00 sc=00 j9=FF l=0 t=976 q=D b=0 c=0 B=0 C=0 d=0 f=-`, then an empty log.
  - So 27,801 passes and 896,749,056 checked reads of `$3B` and `$3C`, with no wrong read.
- **The watcher (`summary.md`, `watch.log`):**
  - **Miss mode:** 16:33:11 to the 60-minute limit at 17:33:11, with no miss captured.
  - **References:** 32 in all (10 at the start, 12 heartbeat checks, 10 at the end), every one classed `ref`, PHI2
    high at 5.01 V throughout.
  - **The end:** ACK at 17:33:15 UTC (seen 17:33:22), the last references and the summary at 17:34:45.
- **VCC:** 5.20 V at power-on; not read at the end, by the owner's ruling for the series.

**Reading (fixed before the run):** clean means only "not seen on the rig on the brick" (A21). With T1 clean on the
Mega's 4.97 V, the rig has now run two hours on this Alliance without a miss. Every other RAM test plan was set aside
by the owner during this run (RAMRIG.md, *Rulings*), so no run follows unless the owner decides one.

## After the run: the rig taken down (owner, 2026-11-28)

- The owner powered the rig down and cleared the desk. The 74HC00 `54AG5VM G4` went back into the ACE's U14, ending
  the borrow (2026-11-28, date only).
- The ACE runs the 74HC00 and the Hitachi from now on (owner's design ruling, 2026-11-28). The 2625 goes back into
  U7 only for NT-A's legs, on the ACE Alliance RAM Patch.
- The RAM investigation is ended for now, except NT-A.
