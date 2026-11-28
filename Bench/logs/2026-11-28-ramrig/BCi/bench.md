# The bench check, step 5: the inject build

**The rig:** as in `../BC`, with the Hitachi, the 74HC00 `54AG5VM G4` and the probes unchanged.

- **Flashed:** the inject build at 12:14:49 UTC (`64df6faf…`, as in PROOF.md); avrdude wrote and verified 5,860
  bytes.
- **riglog.py:** `riglog.log`, 3 minutes, `--final --dump`. The banner `RR inject start v1.0 inject=80` came at
  12:14:55.7 UTC.
- **The watcher:** `watch.py BCi --refs-start 3 --refs-end 3 --limit-min 2 --max-misses 6`, at 192.168.0.163.

## The result: the counting, the sticky record and the pulses are right

- **The watcher's pulses:** 3 references at 15.01 cycles, then 6 miss captures, 12:15:45–12:16:37 UTC, about 10.4 s
  apart and alternating:
  - `probe` at 99.07 cycles (49.53 µs), three of them;
  - `other` at 51.03 cycles (25.52 µs), three of them.

  Each is classed as the 6502's path gives it. The 6-miss alert came at 12:16:37, with ACK at 12:16:49.
- **The status lines:**

      12:15:55.8  RR inject n=464  ... sc=21 j9=DE ... c=6  C=3,0,0,0,0,3,0,0 d=6 f=D7,00,00,F7
      12:16:55.8  RR inject n=928  ... sc=21 j9=DE ... c=12 C=6,0,0,0,0,6,0,0 d=6 f=D7,00,00,F7
      12:17:55.1  RR inject n=1386 ... sc=21 j9=DE ... c=18 C=9,0,0,0,0,9,0,0 d=6 f=D7,00,00,F7  (q=D)

  - **The counts:** 6 a minute, which is passes 1, 81, … 401 in the first 464. That makes 18 by pass 1,386, half on
    D0 and half on D5.
  - **The sticky record:** `sc=21` (D0 and D5), and `j9=DE` (PB0 and PB5 cleared).
  - **No wrong `$3B` read** (`b=0`).
  - **The first injection** is `D7,00,00,F7`: page `$D7` read as `$F7`, a D5 flip.
  - **The pauses** were 1,242 µs and 1,295 µs (`t=`).

## A finding: the dump loses whole 128-byte blocks between the Mega and the Mac

**The dump** at 12:17:55 listed **10** `RL` entries, but the line before it counts **18** misses.

**The firmware isn't losing them.** In `rigcheck.py`'s interpreter, run on the inject build
(`../tools/injlog.py`, `../tools/injlog2.py`), every injection had its entry in the dump:
- 6 injections in 6 passes, with a minute line between them: 6 entries;
- 4 injections with the injection countdown ticking in the passes between: 4 entries.

**`../BC/riglog-01.log` (the miswired run) shows where they go.** Its ring was full, so its dump should have held 1,024
entries:
- it held 785, every line well-formed;
- the entries step through page and Y one read at a time, and the gaps are **8 entries (128 bytes) each**, 30 of them,
  with the lines either side intact.

**Reading:** a long burst at 1,000,000 baud loses whole 128-byte blocks on its way to the Mac. That's the size of the
USB chip's buffer: the Mega's 16U2 (the port is `usbmodem`), with its serial-to-USB buffer of 128 bytes. The dump is
the only long burst.
- **Not affected:** every status line so far has been whole (2 in `riglog-02.log`, 9 in `../BC/riglog.log`, 3 here),
  and each is shorter than two blocks.
- **Not a reading about the RAM.** In T1, the counts, the per-bit counts, the sticky record and each minute's `f=`
  come in the status lines; only the dump's list of misses can come back short.

**Afterwards:** the normal build went back on at 12:22:29 UTC (`ea83bbb4…`, 5,716 bytes written and verified).

## The dump paced (owner's ruling, 2026-11-28), and checked on the bench

- **The change:** `gen.py`'s new `DUMP_GAP_LOOPS = 4000`. After each `RL` line, the dump empties the transmit ring and
  waits 1 ms. The status lines and the replay are unchanged. The old `gen.py` is kept as `../tools/gen.py.before-dump-pacing`.
- **The proof, rerun:** 103 checks, every one passing. The 19-entry dump is complete, in order, and now takes a 26.2 ms
  pause. `fixed` and `alternate` are byte for byte the same as before. The new hashes:
  - normal `546ff8ad…` (5,726 bytes);
  - inject `ab6c0c68…` (5,870 bytes).
- **On the bench:** the new inject build was flashed at 12:27:31 UTC (5,870 bytes verified). `riglog-paced.log` ran
  3 minutes with `--dump`:
  - the counts were as before: `c=18`, `C=9,0,0,0,0,9,0,0`, `sc=21`, `j9=DE`;
  - **the dump listed all 18 entries**, alternating `F7` (D5) and `D6` (D0).
- **The new normal build** was flashed at 12:30 UTC (`546ff8ad…`, 5,726 bytes written and verified). It's the build for T1.
