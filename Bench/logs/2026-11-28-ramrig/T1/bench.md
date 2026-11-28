# T1: the bench, as the owner reported it

**The change from the bench check (BC):** the RAM. The Hitachi came out and the second Alliance went in, with the power
off. Everything else was unchanged.

**The rig:**
- **The RAM:** the Alliance AS6C62256, 2625, lot CU38037B05W1G, the second Alliance. It failed on the ACE in SCOPEROM L4
  and L4b, on D0 and D5.
- **The 74HC00:** TI SN74HC00N `54AG5VM G4`, the ACE's U14, borrowed.
- **The Mega:** the normal build `546ff8ad…` (the dump paced, `../BCi/bench.md`).
- **VCC:** 4.97 V on the breadboard, read once for the series (owner's ruling, 2026-11-28).

**The probes:** CH1 PHI2 at 74HC00 pin 10; CH2 D5 at the Mega's A5; CH3 D5 at RAM pin 17 (re-clipped on the 2625, its
ground on pin 14); CH4 PA0's stand-in at D51.

**The start:**
- The owner powered on and said "ready".
- `riglog.py` (60 minutes, `--dump`) opened the port at 12:40:02.9 UTC. The banner `RR normal start v1.0` came at
  12:40:03.8, which is where the rig's count starts.
- The watcher started about 3 s later: `watch.py T1 --freq 2 --host 192.168.0.163`, SCOPEROM's defaults (60 minutes,
  20 misses, references every 5 minutes, 10 at each end).

## The first references (agent)

- **Classes:** all 10 (12:40:22–12:41:39 UTC) were classed `ref`, at a pulse of 15.01 cycles. PHI2 was high at
  5.07 V. The watcher went to miss mode at 12:41:39.
- **D5's pattern (`../tools/d5pattern.py`):** it matches SCOPEROM L2's in 189 of 190 cycles in every reference.
  - The one difference is cycle +18, the dummy read of the unwritten `$0250`. It's 1 on the 2625, as it was on the
    Hitachi in BC.
  - CH2 and CH3 agree in all 190 cycles.
- **The first status line** (12:41:03.8): `n=464 r=14966784 sb=00 sc=00 j9=FF ... c=0`.

## The result: clean, "not seen on the rig"

- **The rig's record (`riglog.log`):**
  - 60 status lines (12:41:03.8–13:39:08.3 UTC), every one whole, each with `d=0`, `f=-`, `sb=00`, `sc=00` and
    `j9=FF`.
  - The pauses (`t=`) were 910–990 µs.
  - At 13:40:03.2 riglog asked for a line and the dump:
    `RR normal n=27800 r=896716800 sb=00 sc=00 j9=FF l=0 t=976 q=D b=0 c=0 B=0 C=0 d=0 f=-`, then an empty log.
  - So 27,800 passes and 896,716,800 checked reads of `$3B` and `$3C`, with no wrong read.
- **The watcher (`summary.md`, `watch.log`):**
  - **Miss mode:** 12:41:39 to the 60-minute limit at 13:41:40, with no miss captured.
  - **References:** 32 in all (10 at the start, 12 heartbeat checks, 10 at the end), every one classed `ref`.
  - **One empty read:** capture 17 at 13:11:52, 3 s after a heartbeat reference, gave 0 points. SCOPEROM's watcher
    did the same in L1, L2 and L4. The rig's line for that minute shows no new miss.
  - **The end:** ACK at 13:41:44 UTC, and the watcher's last references and summary at 13:43:15.
- **VCC:** not read, by the owner's ruling (4.97 V for the series).
- **The rig kept running after riglog closed** (no reset) until the watcher ended. Those minutes aren't in the rig's
  record.

**Reading (fixed before T1):** T1 is clean, which means only that a miss was "not seen on the rig" (A21). The same chip
with the same 74HC00 failed on the ACE in SCOPEROM L4 and L4b. RAMRIG.md's rule for a clean T1: **stop and evaluate**.
T2–T4 aren't run.
