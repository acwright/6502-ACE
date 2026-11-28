# The bench check: the bench, as the owner reported it

**The rig:** the Hitachi HM62256LP-70 `JAPAN 0432 03225993` in the RAM's place, and the ACE's 74HC00 `54AG5VM G4`
(borrowed from U14). The normal build is flashed (`ea83bbb4…`).

**VCC (owner):** 4.97 V with the chips in. The owner ruled that this is the series' only VCC reading: VCC isn't read
again for this test series (see RAMRIG.md, *Rulings*).

**The scope** is at 192.168.0.163 this sitting (DHCP).

## Step 2: the probes (`probecheck.py`, 11:55 UTC)

`probecheck/`: five captures triggered on PHI2.
- **PHI2:** a period of 500.3 ns in every capture, high at 5.06 V.
- **CH2 and CH3 (D5 at the Mega's A5 and at RAM pin 17):** they agree on all 239 cycles in all five captures, and D5 was
  high in 36–125 of them.
- **CH4 (PA0's stand-in):** at about 0 V across the whole window in all five captures, with spikes from −1.96 to
  +6.87 V. It should be high between pulses; the status line below explains why it wasn't.
- **Not yet checked:** PHI2's high time. probecheck doesn't measure it.

## Step 4: the status line (`riglog-01.log`, 11:56 UTC): the rig fails with the Hitachi

`riglog.py` ran for 15 s, then asked for a line and the log (`--final --dump`):

    RR normal n=22 r=709632 sb=FF sc=3F j9=C0 l=0 t=0 q=D b=354794 c=309100 ... d=663894 f=?

- **The $3B reads:** 354,794 of 354,816 were wrong.
- **The $3C reads:** 309,100 were wrong.
- **The log** (785 entries, the newest misses):
  - every entry from `FB,0A` on reads `$FF` for both bytes;
  - the first two (`FB,00` and `FB,01`) read `$FB` for both, the byte the Mega had just driven as the "ROM".
- **D6 and D7** never count as wrong in a `$3C` read, because every page from `$C0` to `$FE` has them set.

**Reading:** the RAM isn't driving the data bus on its reads. The port reads the bus floating with its last charge.
That's a fault in the rig, not a reading about the RAM: the Hitachi is the control. The bench check stops until it's
found by measurement.

## The diagnosis

**PHI2's high time, and PA0 (12:03 UTC, `diag/pa0.*`).** The script was `ch4levels.py`, a diagnosis-only scope script
(`../tools/ch4levels.py`). It reads CH4 in the middle of each PHI2-high and PHI2-low half-cycle.
- **PHI2:** high for 250.7 ns on average (248–252 ns), so step 2 is met: a 500.3 ns period with 250 ns high.
- **PA0's stand-in moves:** high for 50–86 of 239 cycles and low for the rest, with no change inside a cycle. That's
  the miss pulses back to back, as the status line said. The firmware and CH4 both work.

**`/OE` at RAM pin 22 (`diag/oe-pin22.*`):** CH4 moved there, power off for the move. It was **high in all 239 cycles
in all three captures**, in PHI2-high and PHI2-low alike, at 4.0–5.9 V. `RB` never falls, so the RAM's output is
never enabled, which fits the floating bus. `PHI2` reaches the gate's pin 10 (CH1), and the output sits at a powered
high, so the next point is the other input, `RWB` at the 74HC00's pin 9.

**`RWB` at the 74HC00's pin 9 (`diag/rwb-pin9.*`):** CH4 moved there, power off for the move. It was **low in all 239
cycles in all three captures**, never above 1.4 V (−1.1 to +1.4 V, ringing). The firmware drives `RWB` on PB1, which is
D52 (`gen.py`, `PB_RWB = 0x02`; pins_arduino.h). So `RWB` isn't reaching the gate. With `RWB` low, `RB` stays high,
which is the stuck `/OE`. `WB` falls on every PHI2-high, so the RAM takes a write each cycle. Its outputs are off
then, so nothing contends, and the firmware's set-up writes rerun at every reset.

**The fix (owner):** found and fixed in the `RWB` wiring, power off.

**`RWB` at pin 9 again (`diag/rwb-pin9-fixed.*`):** high on 229–230 of 239 cycles and low on 9–10 single cycles,
changing only at PHI2's fall. That's the replay's reads and writes.

**Step 4 again (`riglog-02.log`, 12:03 UTC):** 15 s, then a line and the log:

    RR normal n=112 r=3612672 sb=00 sc=00 j9=FF l=0 t=0 q=D b=0 c=0 B=0 C=0 d=0 f=-

That's 112 passes and 3,612,672 checked reads, with no miss and an empty log.

**`riglog-01.log` was taken with `RWB` miswired.** It's kept as the record of the wiring fault, not as a reading of the
Hitachi.

## The bench check, run (12:05 UTC on)

- **`riglog.py`:** `riglog.log`, 9 minutes with `--final`. The banner `RR normal start v1.0` came at 12:05:13.4 UTC.
- **The watcher:** `watch.py BC --freq 2 --host 192.168.0.163 --limit-min 5`. Its files are in this folder.

**Step 2, the probes:** all 10 starting references (12:05:32–12:06:48) were classed `ref`.
- The pulse was 7.505 µs (15.01 cycles).
- PHI2 was high at 5.08 V.
- Its 500.3 ns period and 250.7 ns high time are under *The diagnosis*.

**Step 3, D5's pattern against SCOPEROM L2 (`../tools/d5pattern.py`).** For each capture, D5 at CH2
(the "CPU end") is averaged 30–10 ns before each PHI2 fall, and the cycles are numbered from the write that drops PA0.
The comparison covers cycles −164 to +25 (190 cycles):
- **L2's 32 references give one pattern.** The exception is #1, the first pass after reset, which runs the reset code.
- **The rig's 10 references give one pattern,** the same in all 10. It matches L2's in 189 of 190 cycles. CH2 and
  CH3 agree in all 190 of every capture, on the rig as on the ACE.
- **The one difference is cycle +18,** where D5 is 0 on the ACE and 1 on the rig. The bus model (`busmodel.py`, both
  the `rig` and `ace` modes) says it's the third cycle of `bra` at `$024E`: a dummy read of `$0250`. That's one byte
  past the 80 loop bytes at `$0200`–`$024F`, and neither the scope ROM nor the rig writes it. So it holds whatever that
  chip's cell holds. On the rig it was also written while `RWB` was miswired.
- **Reading:** the replay matches the ACE's bus cycle for cycle wherever the byte is set. Step 3 passes.

**Step 4, the status lines (`riglog.log`):**
- Eight minute lines and a final line (12:14:12.8 UTC), all with no miss.
- The final line: `n=4166 r=134378496 sb=00 sc=00 j9=FF l=0 t=955 q=Q b=0 c=0 B=0 C=0 d=0 f=-`.
- The pauses (`t=`) were 910–966 µs.

**The watcher (`summary.md`):** 21 references, all classed `ref`, with the 15.01-cycle pulse; no miss in its 5-minute
limit (12:06:49–12:11:50); ACK at 12:12:34; 10 references at the end.

**Steps 1–4 pass with the Hitachi and the normal build.** Next: step 5, the inject build.
