> **Archived 2026-11-28.** SCOPE's record is now in AC6502-ACE `Bench/`: the two sessions in `LOG.md` (2026-11-23 and 2026-11-24), their data and run logs in `logs/2026-11-23-scope/` and `logs/2026-11-24-scope-rb/`, the scripts in `tools/scope/`, and what they found in `ALLIANCE-RAM.md`.
# SCOPE: the RAM read hold, measured (2026-11-23)

The first scope work on the read-hold fault (P11, P18; the doc "RAM Read Hold: 2 MHz and the One-Wire Fix"). P11 dropped
scope work on purpose because it meant the owner reading the screen. Here an agent drives the owner's Rigol over LAN
SCPI and reads the waveforms itself; the owner only places probes and swaps chips.

**The questions:** how much hold the as-built circuit gives, which part of it each U14 lot and the 74HCT00 change,
and how much margin the one-wire fix has. Not the voltage sweep: the bench supply doesn't fit this desk, so every run is
on the ACE's own supply.

**Read [the evaluation](#evaluation-2026-11-24) at the end first.** It was written after the session, at the owner's
request, and it supersedes the *Reading* paragraphs, *Where it stands* and *Next* below. The results themselves stand,
with the decodes corrected in place.

## Equipment

- **Scope:** Rigol DS1054Z unlocked to 100 MHz; `*IDN?` gives `RIGOL TECHNOLOGIES,DS1104Z,DS1ZA182913387,00.04.04.SP4`.
  SCPI over TCP at 192.168.0.164:5555 (`tools/rigol.py`). 1 GS/s with one channel, 500 MS/s with two, 250 MS/s with
  three or four.
- **Probes:** the scope's own 10x probes with their standard ~15 cm ground clips (ground springs, a DIP test clip and
  soldered probe points aren't possible on this setup). Expect ringing for ~30 ns after each edge; trust threshold
  crossings and A/B comparisons, not the wiggles.

## The ACE as configured (owner, 2026-11-23)

- ACE Board Rev 1.0 (RAM Patch 1.1), running the BIOS only (2.2.0 in its EEPROM), at the BASIC prompt. No cart.
- **J1 at 2 MHz** (measured: 2.000 MHz, 50% duty).
- **All IO on**; the CF card fitted.
- **U7:** the Alliance AS6C62256 (2303), pin 22 bent out of the socket.
- **U14:** 74HC00, TI `63ANVHK E4` (P11's failing lot).
- **As built:** a jumper wire from U14 pin 8 (`RB`) to U7 pin 22. No breadboard. For the one-wire fix, the jumper moves
  to U14 pin 6 (inverted `RWB`).
- The ACE's own supply. **VCC at TP1–TP2: 5.15–5.16 V** (owner's meter, about 23:00 UTC), matching PHI2's high level
  on the scope (about 5.15 V). It has drifted up from the 5.12–5.13 V of the P18 runs; the owner has also seen 5.17 V
  on this supply. Nothing was reconfigured or power cycled between those readings.

## Probe calibration (scope's 1 kHz calibration output, `tools/comp.py`)

Error = the level just after an edge against the settled level, as a share of the 3 V step.

| Channel | Before | After |
|---|---|---|
| CH1 | about 4% under-compensated | about 0.8% (stable over repeated reads; left there) |
| CH2 | about 2% under-compensated | 0.2% |
| CH3 | 0.2% | not touched |

At this size a compensation error is a slow tail over tens of µs and doesn't move a ns edge's threshold crossing.
Channel-to-channel skew was **not** measured: the three probes can't share one point on the board. It cancels in
every same-channel A/B comparison; absolute delays carry it (around 1 ns for matched probes). It can be measured
later with all three on the calibration terminal.

## Signals (ACE Rev 1.0 netlist, checked 2026-11-23)

| Signal | Pins |
|---|---|
| PHI2 | U1.37, U14.10, U14.12, U2.25 (VIA), U20.6, U4.27 (ACIA), J1.2, J17.17, J18.17 |
| `RB` (as built, the RAM's `/OE`) | U14.8, U7.22 |
| `RWB` | U1.34, U14.4, U14.5, U14.9 |
| Inverted `RWB` (the one-wire fix) | U14.6, U14.13 |
| D5 | U1.28, U7.17 |
| GND | U1.21, U7.14 |

U14 pin 9 is `RWB`, not PHI2 (an agent said otherwise at first; CH1 was moved to pin 10 before any run).

## Results

### 1. PHI2 at U14 pin 10 (CH1 alone, 1 GS/s)

2.000 MHz, 50% duty, high about 5.16 V, fall under 6 ns (the scope's own rise time is about 3.5 ns). The fall
through 2.5 V is clean and single. After it the trace rings at about 70 MHz to about −1.7 V and settles in about
30 ns: mostly the ground lead (a 74HC input clamps near −0.5 V). Screens: `data/phi2-cycles.png`, `data/phi2-fall.png`.

### 2. PHI2 falling to `RB` rising, as built, `63ANVHK E4` (about 22:50 UTC)

CH1 PHI2 at U14 pin 10, CH2 `RB` at U7 pin 22, 500 MS/s, 80 single captures triggered on PHI2 falling at 2.5 V
(`tools/delay.py`); 75 were read cycles (`RB` rises), 5 were writes. Crossings interpolated between 2 ns samples.

| Measured at | Mean | Range | SD |
|---|---|---|---|
| 2.5 V | 9.49 ns | 9.21–9.71 | 0.10 |
| 1.4 V (near the RAM's input threshold) | 6.48 ns | 6.27–6.69 | 0.10 |

Data: `data/delay-asbuilt-63ANVHK.json`. P18's paper estimate was "about 12 ns" (through a 74HCT00, typical).

**Reading:** the RAM is told to let go about 6.5 ns after PHI2 falls; its datasheet allows 0–20 ns more to release,
and the CPU needs 10 ns. So the byte survives only if this Alliance takes more than about 3.5 ns to release. This is
the command to let go, not the release itself: D5 is the next step.

### 3. The same, CH1 moved to PHI2 at U2 pin 25 (the VIA), `63ANVHK E4` (about 23:05 UTC)

CH1 moved off U14 so U14 can be swapped; CH2 unchanged on U7 pin 22. 60 captures, 55 read cycles. VCC 5.15–5.16 V.

| Measured at | Mean | Range | SD |
|---|---|---|---|
| 2.5 V | 7.80 ns | 7.63–7.99 | 0.08 |
| 1.4 V | 4.88 ns | 4.71–5.05 | 0.07 |

About 1.7 ns shorter than at U14 pin 10: PHI2 reaches U2 pin 25 later than U14 pin 10 (or the moved probe and
ground see the edge differently). This is the baseline for the U14 swaps that follow; absolute delays depend on
where PHI2 is taken, and none of these is at the CPU's own pin 37, where the hold is defined. Data:
`data/delay-baseline-U2p25-63ANVHK.json`.

### 4. U14 = 74HC00 TI `54AG5VM G4` (P11's "clean" lot), as built (about 23:08 UTC)

Power off, U14 swapped, the pin 8 jumper re-seated, probes untouched. VCC 5.16 V. 60 captures, 53 read cycles.

| Measured at | Mean | Range | SD | Against `63ANVHK E4` (result 3) |
|---|---|---|---|---|
| 2.5 V | 5.06 ns | 4.98–5.15 | 0.05 | 2.74 ns sooner |
| 1.4 V | 2.72 ns | 2.58–2.93 | 0.09 | 2.16 ns sooner |

**`romreads` at 2 MHz, this chip, as built** (23:09–23:14 UTC, 2,048 passes; log
`cart-reads/logs/romreads-2026-11-23T23-09-56-SCOPE_2MHz_U14_54AG5VM_asbuilt_5V16`): **45 failures**, page `$D3`
37 and page `$ED` 8. **Corrected 2026-11-24** (an independent audit of the decodes, rechecked by hand against BIOS
2.2.0): 33 of the 45 are wrong compares, whose bad value isn't kept, so only 12 decode, and every one of them read
`$00`. The 8 on `$D3` match the ROM on `$F3`, `$F7` or `$FB`, so D5 alone can't be told from D5 with D2 or D3 (2.2.0
fills those pages with zeros); the 4 on `$ED` match `$FD` (D4). The page differs from P11's `$DF`, but not because the
ROM changed: in BIOS 2.0.2 and 2.2.0 alike, a D4 or D5 flip on any page `$C0`–`$EF` changes at least 90% of the
page's bytes, so `romreads` would see the flip on any page. The failures came steadily through the run (5 by pass
128, 28 by 1024, 45 by 2048).

**Reading:** this lot raises `RB` sooner, and it fails at 5.16 V. That fits the read-hold explanation (earlier
release, worse hold). P11's 0, 0 for this lot (2026-11-10) was at an unmeasured voltage. The A/B against
`63ANVHK E4` at the same voltage is next.

### 5. U14 = `63ANVHK E4` again, as built (about 23:20–23:32 UTC): the A/B

Power off, U14 swapped back, the jumper re-seated, probes untouched. VCC 5.15 V. 60 captures, 56 read cycles:
2.5 V **7.81 ns** (7.63–7.98, SD 0.08), 1.4 V **4.89 ns** (4.76–5.06, SD 0.07). The same as result 3 (7.80, 4.88)
after a refit, so the chip-to-chip differences are real and the setup repeats.

**`romreads` at 2 MHz, this chip, as built** (23:27 UTC; log
`cart-reads/logs/romreads-2026-11-23T23-27-13-SCOPE_2MHz_U14_63ANVHK_asbuilt_5V15`): **14 failures**, all page `$CF`,
accumulating steadily. **Corrected 2026-11-24:** 7 are `$CF` read as `$EF` (D5, 0 to 1), 1 is `$CF` read as `$FF`
(D4 and D5 together, at `$CF78`), and 6 are wrong compares, bit not kept.

| U14 | `RB` after PHI2 falls, 2.5 V / 1.4 V | `romreads`, 2 MHz, as built |
|---|---|---|
| `54AG5VM G4` | 5.06 / 2.72 ns | 45 (5.16 V) |
| `63ANVHK E4` | 7.81 / 4.89 ns | 14 (5.15 V) |

**Reading:** the gate that raises `RB` 2.7 ns sooner fails about three times as often, as the read-hold explanation
predicts. This reverses P11's labels (2026-11-10, voltage unmeasured: `63ANVHK E4` 108, 65 and 157, 110;
`54AG5VM G4` 0, 0). One `romreads` run each, and the rate is known to swing several-fold, so the ratio is a hint;
the direction and the delays are the finding. **Not explained:** each chip fails on different ROM pages (`$CF`
here; `$D3` and `$ED` with `54AG5VM G4`), the same pointer-byte misread both times.

### 6. U14 = 74HCT00 TI `18ANHYM G4`, as built (about 23:34–23:42 UTC)

Power off, U14 swapped, the jumper re-seated, probes untouched. VCC 5.15 V. 60 captures, 57 read cycles: 2.5 V
**9.74 ns** (9.42–10.01, SD 0.13), 1.4 V **6.86 ns** (6.69–7.11, SD 0.09).

**`romreads` at 2 MHz, as built** (23:36 UTC; log
`cart-reads/logs/romreads-2026-11-23T23-36-49-SCOPE_2MHz_U14_HCT_18ANHYM_asbuilt_5V15`): **4 failures**: `$CF`
read as `$EF` (D5), `$E3` read as `$F3` twice (D4), and one wrong compare on `$DB` (bit not decodable). All 0 to 1.

| U14 | `RB` after PHI2 falls, 2.5 V / 1.4 V | `romreads`, 2 MHz, as built, 5.15–5.16 V |
|---|---|---|
| 74HC00 `54AG5VM G4` | 5.06 / 2.72 ns | 45 |
| 74HC00 `63ANVHK E4` | 7.81 / 4.89 ns | 14 |
| 74HCT00 `18ANHYM G4` | 9.74 / 6.86 ns | 4 |

**Reading:** the later the gate raises `RB`, the fewer the failures, across all three chips: the first measurement
that ties the gate's timing to the fault, and the read-hold explanation's prediction. One run each.

**New: at 5.15 V the 74HCT00 alone doesn't make 2 MHz clean.** P11 soaked it for an hour with 0 errors, at a voltage
nobody measured (2026-11-11). Here it fails 4 times in 2,048 passes. So the P11 guidance ("a 74HCT00 in U14 runs
the ACE at 2 MHz") holds only at a lower supply; the one-wire fix is the fix. Not yet acted on anywhere: for the owner.

### 7. The one-wire fix, U14 = `54AG5VM G4` (the fastest gate) (about 23:44–23:52 UTC)

Power off, U14 swapped, the jumper's U14 end moved from pin 8 to **pin 6** (inverted `RWB`); its other end stays on
U7 pin 22, and CH2 stays on U7 pin 22, now the RAM's new `/OE`. VCC 5.15 V.

**`/OE` at PHI2's fall:** in 57 of 60 captures it stayed low through the end of the read and beyond (no rise within
50 ns): the RAM keeps driving. In 3 it rose, at 16.5 ns (1.4 V) / 18.4 ns (2.5 V) after PHI2 fell: cycles where a
write follows, `RWB` falls and the inverter turns `/OE` off. As built, this chip turned the RAM off at 2.7 ns (1.4 V).
Screen `data/one-wire-fix-54AG5VM-200ns.png`: CH2 low, with the probe's coupled ringing at each PHI2 edge.

**`romreads` at 2 MHz** (23:46 UTC; log
`cart-reads/logs/romreads-2026-11-23T23-46-45-SCOPE_2MHz_U14_54AG5VM_one-wire-fix_5V15`): **1 failure**, a wrong
compare on page `$EB` between passes 640 and 768 (corrected 2026-11-24: the log's progress lines read 0 at pass 640
and 1 at 768), none after; the bit can't be decoded from a compare. Against 45 as built with this chip.

**Reading:** 45 to 1 with the worst gate, but not 0. This is the first `romreads` run ever made with the one-wire fix.
Not yet eliminated, one at a time: (a) chance; (b) CH2's probe and ground lead on the RAM's `/OE`; (c) the ROM, which
is still on `RB` from this fast gate and supplies the data byte that `romreads` compares, so a ROM-side read-hold
miss would also show as a wrong compare. The planned one-wire-fix configuration keeps the 74HCT00 for (c).

### 8. The one-wire fix, `54AG5VM G4`, CH2 unclipped from U7 pin 22 (about 23:55–00:00 UTC)

Nothing else changed; VCC 5.13 V. **`romreads` at 2 MHz: 28 failures**, all page `$EF` (log
`cart-reads/logs/romreads-2026-11-23T23-55-12-SCOPE_2MHz_U14_54AG5VM_one-wire-fix_noCH2_5V13`), steady through the run.
Decoded against BIOS 2.2.0: all 13 decodable bad reads are **the pointer `$EF` read from RAM as `$FF` (D4, 0 to
1)**; 15 are wrong compares (bit not recorded). So the RAM's pointer read still failed with the one-wire fix: 1 with CH2
on `/OE`, 28 without.

**To eliminate, in order:**
1. **The jumper.** CH2's clip and the jumper shared U7's bent pin 22; unclipping CH2 may have disturbed it. Meter
   check: pin 22 to U14 pin 6 beeps, pin 22 to pins 21 and 23 doesn't.
2. **`/OE` picking up glitches on the jumper wire.** Run 7's screen shows spikes on CH2 at every PHI2 edge, taken
   then for probe ringing. If real and crossing the RAM's threshold at PHI2's fall, the RAM stops driving at the
   wrong moment; the probe's ~15 pF would damp them (1 against 28). A Rev 1.1 track is short, not a loose wire.
   Test: CH2 back on, `romreads` again (A/B/A), then `/OE` at the finest timebase.

**A paper point, to verify against the AS6C62256 datasheet before anything changes:** the one-wire fix's "at least
20 ns" (P18: `tAH` 10 ns + `tOH` 10 ns) holds when the next address stays in RAM. In `lda (zp),y` into ROM or the
cart the next address has A15 high, which deselects the RAM by `/CE`; that release (`tCHZ`) has a maximum and no
minimum, so the guarantee is the CPU's `tAH`, 10 ns, against the CPU's `tDHR`, 10 ns: no margin. If the datasheet
confirms it, the doc's and the Reddit post's "20 ns guaranteed" overstate the margin for these reads.

### 9. CH2 back on U7 pin 22, the A/B/A (about 00:05–00:10 UTC)

Owner's checks first: pin 22 to U14 pin 6 reads 0.5 Ω, no shorts to the neighbouring pins, clips solid, chips seated.
So the jumper is ruled out. CH2 re-clipped exactly as before; VCC 5.15 V. **`romreads` at 2 MHz: 1 failure** (a wrong
compare on `$CF`, after pass 1024; log `cart-reads/logs/romreads-*-SCOPE_2MHz_U14_54AG5VM_one-wire-fix_CH2on_again`).

| One-wire fix, `54AG5VM G4` | VCC | `romreads` failures |
|---|---|---|
| CH2 on U7 pin 22 (run 7) | 5.15 V | 1 |
| CH2 off (run 8) | 5.13 V | 28 |
| CH2 on again (run 9) | 5.15 V | 1 |

**Finding:** the probe on the RAM's `/OE` changes the result by about 28 times. Its only physical effect on pin 22 is
about 15 pF and a ground lead, so the one-wire fix as built here (a loose jumper from U14 pin 6) is sensitive to what
happens on `/OE` at PHI2's edges. Next: `/OE` at the finest timebase, triggered on PHI2 falling, bearing in mind the
probe damps what it shows.

### 10. The RAM's `/OE` at PHI2's fall, one-wire fix, `54AG5VM G4`, CH2 on (about 00:15–00:25 UTC)

CH1 PHI2 at U2 pin 25, CH2 `/OE` at U7 pin 22 (0.5 V/div), 500 MS/s, triggered on PHI2 falling (`tools/oe.py`,
`tools/pulse.py`; data `data/oe-one-wire-fix-54AG5VM.json`, `data/oe-pulses-54AG5VM.json`).

- **During reads `/OE` stays low through PHI2's fall** (86 of 100 captures; corrected 2026-11-24 from 91: `oe.py`
  classifies only by `/OE` 55–70 ns after the edge, so it counted 5 write-to-read turnarounds, `/OE` high at PHI2's
  fall, as low). The only disturbance is a spike of about 0.5 V (median peak 0.50 V, at most 0.56 V) 3–5 ns after the
  edge, well under the RAM's input threshold.
- **Before a write, `/OE` turns off** (9 of 100), as designed.
- **After a write, `/OE` falls about 23 ns after PHI2 falls** (6 of 150 captures: `/OE` high through the end of the
  write cycle, low from about 23 ns). The 23 ns was read off the traces, about 23.7 ns at 1.4 V; `pulse.py`'s own
  timings came out empty, because `/OE` was already high when each capture began (noted 2026-11-24). So after a write
  the RAM drives again from about 23 ns: real data for the write
  race P18 analysed on paper (25–45 ns). An agent first misread these as glitch pulses; they're write-to-read
  turnarounds.

**Not explained:** why CH2 on pin 22 gives 1 failure and CH2 off gives 28 (runs 7–9). The probe damps what it shows,
so a quiet `/OE` with the probe on says nothing about `/OE` without it. Two tests, owner's choice: (1) the Rev 1.1
combination, one-wire fix with the 74HCT00, CH2 off; (2) 22 pF from pin 22 to ground in place of the probe, with the
`54AG5VM G4`. Change 10's wire under the ACE plays the same part as this jumper.

### 11. The Rev 1.1 combination: one-wire fix + 74HCT00 `18ANHYM G4`, CH2 off (about 00:26–00:36 UTC)

Power off, the 74HCT00 in U14, the jumper on U14 pin 6 and U7 pin 22, CH2 unclipped. VCC 5.16 V. **`romreads` at
2 MHz, twice: 28 and 15 failures** (logs `cart-reads/logs/romreads-2026-11-24T00-26-39-…run1`,
`…T00-31-32-…run2`). Decoded: run 1, page `$EF` 27 (17 the pointer `$EF` read from RAM as `$FF`, D4 0 to 1; 10
wrong compares) and page `$D9` 1 (a wrong compare); run 2, page `$EF` 15 (9 pointer misreads `$EF` as `$FF`, 6 wrong
compares).

**Reading:** on this bench, at 2 MHz and 5.16 V, the one-wire fix with the 74HCT00 does not stop the pointer misread.
For comparison, as built with the 74HCT00 gave 4 (run 6), but with CH2 on pin 22, which runs 7–9 showed can cut the
count about 28 times, so the two aren't directly comparable. Note: `romreads` was never run with the one-wire fix before
tonight; P18's clean results were `step4d` (pages `$CF` and `$D7`, six lines high), the write check and `check-ram`.
`$EF` (seven high, D4 alone low) is a harsher pattern than either. Next: `busmargin`, to separate pointer targets
in RAM (`$40`–`$7F`: the RAM stays selected) from targets in ROM (`$C0`–`$FF`: A15 deselects the RAM).

### 12. `busmargin`, same setup as 11 (about 00:37–00:41 UTC)

One-wire fix + 74HCT00, CH2 off, 5.16 V, 2 MHz. **0 failures** in 256 passes (log
`cart-reads/logs/busmargin-2026-11-24T00-36-53-SCOPE_2MHz_U14_HCT_one-wire-fix_noCH2_5V16`). It doesn't separate RAM from
ROM targets as hoped: `busmargin` sweeps the pointer's low byte through all 256 values, so only 1 read in 256 has
`$00` on the bus before the high byte, the "seven lines rise, one stays low" transition every failure tonight has
needed. `romreads` has that transition on every read. A RAM-target twin of `romreads` would be a new program.

### 13. The pictures: `RB` against PHI2, both 74HC00 lots, as built (2026-11-24, about 02:50 UTC)

The owner asked for a picture of `RB` against PHI2 with the fast gate; the delay runs above had kept only the
measured delays. `tools/rbcap.py` sets every scope setting itself and records them, and saves every raw trace and
screenshots. CH1 PHI2 at U2 pin 25, CH2 at U7 pin 22 (the jumper from U14 pin 8), 1 V/div, 10 ns/div, 500 MS/s
(60 samples per channel per capture), triggered on PHI2 falling at 2.5 V. PHI2's high level read 5.12 V.

| U14 | Settled read cycles | `RB` after PHI2, 2.5 V | at 1.4 V | Results 3–6 |
|---|---|---|---|---|
| 74HC00 `63ANVHK E4` | 38 | 7.88 ns (SD 0.08) | 5.04 ns | 7.80 / 4.88 ns |
| 74HC00 `54AG5VM G4` | 32 | 5.14 ns (SD 0.06) | 2.81 ns | 5.06 / 2.72 ns |

Both repeat last night's figures within 0.2 ns, after hours and several refits.

- **What the pictures show.** With the `54AG5VM G4`, `RB` starts to rise as PHI2 passes about 2.5 V and crosses
  1.4 V about 2.8 ns after PHI2 does. It has a notch near 4 V, then overshoots to about 6.3 V.
- **PHI2's undershoot.** It reaches about −3 V at the probe (the 2 V/div shot) and rings back to about +0.7 V. The
  15 cm ground leads exaggerate both, so the depth at the pin is unknown.
- **Discarded:**
  - The first capture of the `54AG5VM` run was taken while the ACE's supply was still rising: PHI2 high was 3.97 V
    and `RB` came 9.4 ns late. The scope had been armed before power-on, so that capture is left out of the figures.
  - The first attempt at this capture was labelled `54AG5VM` but U14 held the `63ANVHK E4`. Its delay gave it away,
    and the owner confirmed. Its files were renamed, and `rbcap.py` now refuses to save a run whose delay doesn't
    match the chip named.
- **Files**, in `data/`:
  - `rb-asbuilt-63ANVHK-read.png` and `-persist.png`, with `-raw.json`;
  - `rb-asbuilt-54AG5VM-read.png`, `-persist.png` and `-read-2V.png`, with `-raw.json`.

## Where it stands (00:45 UTC)

*Superseded by [the evaluation](#evaluation-2026-11-24): points 1–4 each rest on one or two runs across a handled
break; point 5 is confirmed against the datasheets.*

1. As built, the later U14 raises `RB`, the fewer the failures: 45, 14, 4 (results 4–6).
2. At 5.15 V the 74HCT00 alone doesn't make 2 MHz clean (4 failures).
3. The Rev 1.1 combination (one-wire fix + 74HCT00) failed `romreads` at 2 MHz (28, 15), with a loose jumper for the
   wire. P18 never ran `romreads` with the wire.
4. A probe on pin 22 cut failures about 28 times (runs 7–9); not explained.
5. Paper: the one-wire fix's "20 ns" doesn't hold when the next address deselects the RAM (to check against the
   AS6C62256 datasheet).

All at 2 MHz, 5.15 V, the worst bit pattern; nothing at 1 MHz yet. Nothing outside this file and the logs has been
changed: the doc, the Reddit post, P18 and the boards still say what they said.

## Next

*Superseded: the next step is the build-up in [the evaluation](#evaluation-2026-11-24), with its own procedure.*

0. **First:** the datasheet check (point 5) and `romreads` at 1 MHz with the setup of result 11.
1. Move CH1 to U2 pin 25 (VIA PHI2), off U14, so U14 can be swapped; re-measure the `63ANVHK E4` as the new baseline.
2. The same measurement with `54AG5VM G4`, then the 74HCT00 `18ANHYM G4`, then `63ANVHK E4` again (A/B/A).
3. D5 at the CPU (U1.28) against PHI2, as built and with the one-wire fix.

## The tools, audited (2026-11-24)

The owner asked for every script to be checked before more tests. An agent with no stake in the read-hold explanation
audited the test programs, the runners and the scope tools.

**The counts are real.** Nothing in the software can create the `romreads` failures or change their counts:
- every run used the same binary (it rebuilds byte for byte), and every log is complete;
- the EEPROM matches the decode image, BIOS 2.2.0, in all 136 records;
- each run took 292.8–293.4 s, which is the cycle count at 2 MHz plus loading and the report, so no interrupt load;
- the IRQ handler, the NMI vector and SerialChrout touch nothing the tests read or compare;
- a fault-injected `romreads` in AC6502-EMULATOR gave exactly the expected totals;
- the scope maths (preamble conversion, interpolation, statistics) recomputes to the figures above.

**What was wrong, all fixed in this file or the tools:**
- The decodes in results 4 and 5 claimed more than the records show (corrected there). Result 7's pass range was
  wrong, and result 10's read count included five write-to-read turnarounds (both corrected).
- `soak.mjs` checked the write check's ROM sum against BIOS 2.1.0 (`6A2F 2D`) by default, but the EEPROM has held
  2.2.0 (`98EE 18`) since 2026-11-23, so every pass of the next soak would have failed. Its default is now
  `build/bios-2.2.0.bin`, which was added (md5 `4f3e45bd…`, the v2.2.0 tag).

**Still standing, to design out of the next checker:**
- The read tests (`romreads`, `busmargin`, step4d, `bankreads`) run with interrupts on (BASIC's `SYS` and the
  loader both `cli`). The active sources are the ACIA's receive interrupt and the keyboard strobes.
- Their 16-bit failure counters wrap without warning. Only voided runs have wrapped so far: the voided 11-22 soak
  reported 4,369, against a true 135,441.
- step4d's CF-window conditions (2, 5 and 7) were not empty in the soaks: the CF card was enabled, so they read its
  registers. Only the VIA-window conditions (3 and 6, with the VIA off) read an empty bus. The soak also labels the
  VIAON build's conditions 3 and 6 with the default build's names, and takes the re-read as the true value without
  checking it against the image.
- `summarise.mjs` decodes against whatever `BIOS.bin` is in the AC6502-BIOS working tree, so re-summarising an older
  log uses the wrong ROM. For pages `$E0`–`$FF`, its "A13-flipped" class describes a 1-to-0 flip, the opposite of
  this fault.
- `delay.py` saves no capture settings, and `oe.py` and `pulse.py` leave the scope's timebase changed.
- `run.mjs` and `daemon.mjs` clear the buffer right after the XMODEM upload, which can lose a program's first line.
- No build hash is logged.

## Evaluation (2026-11-24)

The owner asked for a fresh look before any more tests, because the results weren't repeating and the comments on
the Reddit post said the original gating works on other machines. This evaluation draws on the whole record (P11,
CART-READS, P18, this file), the ACE Rev 1.0 netlist and layout, the VCS Main Board layout, the datasheets, and the
audit above. The owner agreed with it the same night, after correcting two facts (C20 and PHI2, below). Working
files: the session scratchpad's `pcb/` and `datasheets/` folders.

### What should work at 2 MHz

- **By the datasheets, every part on the ACE runs at 2 MHz with the original `RB`/`WB` gating.** At worst-case
  figures the RAM's byte is ready about 300 ns into the 500 ns cycle and the ROM's about 345 ns in; the CPU needs it by
  490 ns.
- **No datasheet guarantees the CPU's 10 ns read hold (`tDHR`) with this gating.** The 74HC00 has no minimum delay,
  and the AS6C62256's output-off times (`tOHZ`, `tCHZ`) have no minimum. The HM62256B's minimum is 0.
- **What normally carries the hold is the bus's own capacitance.** After the RAM lets go, nothing drives the bus
  until PHI2 rises again, and a floating CMOS line keeps its charge for microseconds. Garth Wilson says the same on
  6502.org. That's why the gating works on other machines, none of which runs 67 million worst-case reads.
- **This board shows it too.** On 2026-11-21, step4d's empty VIA-window conditions (3 and 6, with the VIA switched
  off) returned the pointer byte a whole cycle later, about a million times a run, and never once read wrong. The
  ACE's VIA is a W65C22N, which has no bus holders, so that was capacitance alone.
- **So the read-hold explanation is incomplete.** The RAM letting go early can't by itself turn a 0 into a 1.
  Something has to push D5 or D4 past the 65C02's threshold within nanoseconds; the inputs are CMOS, switching
  somewhere between 1.5 and 3.5 V at 5 V.
  - Leakage can't do that. The largest leakage the CF specification allows a card, 450 µA, would move a line
    about 0.1 V in 10 ns.
  - It takes another driver, coupling, ground bounce, or something inside the RAM chip as its outputs switch off.

### What the evidence supports

- **The failures are real hardware events.** The audit above found nothing in the software that creates them or
  changes their counts.
- **The signature is consistent.** A 0 is read as 1, nearly always on D5 or D4 on the ACE, at the end of a read from
  main RAM whose next cycle goes to ROM, the cart or IO.
- **The failing bit follows the RAM chip.**
  - On the KIM's board it fails on D2 with its own Alliance (2039) and on D4 with the ACE's (2303).
  - On the ACE, the 2303 fails on D5 and D4.
  - So the Alliance chip's own per-bit behaviour as its outputs switch off is the leading suspect.
- **Other parts in the same place don't fail.**
  - The Hitachi never failed, in about a dozen runs on two machines.
  - The ACE's banked AS6C4008 read clean in the same loop that failed from U7, in the same session (2026-11-23).
- **Runs back to back with nothing touched agree closely:**
  - 1,023 then 1,010, 97 then 102, and 157 then 110 on 2026-11-10;
  - 21–34 across seven hands-off runs, and 48–114 across eight, on 2026-11-23.
- **The big swings came at breaks where the board was handled.** For the same chips, rates ran from about 20 to
  1,275 a run, and every swing came across a break that included a chip swap, J1 moved, an EEPROM swap, unplugged
  cables, or the board carried to the soldering bench. One untouched session also drifted, from 39 to 5 over 20
  minutes on 2026-11-10.
- **The ACE's peripherals aren't needed.** The KIM is close to a stripped machine (CPU, RAM, ROM, serial), and it
  fails at 2 MHz too.

### What it doesn't support

Each of these rests on one or two runs across a handled break, or on paper:

- **That the 74HCT00 or the one-wire fix cures it.**
  - The 74HCT00 passed 12,288 passes on 2026-11-11, then failed 4 times tonight (result 6).
  - The one-wire fix cured step4d and the bankreads controls with the cart, which was a strong A/B in one session.
    It didn't cure `romreads` without the cart: 28 and 15 (result 11).
- **The 74HC00 lot labels.** The two lots swapped places between 2026-11-10 and tonight.
- **The 5.0 V threshold.** It was found in one session.
- **The CF card's role.** It was already withdrawn on 2026-11-23.
- **The probe effect on `/OE`.** It rests on three runs (results 7–9).
- **That power cycling sets the rate.** No break in the record was a power cycle alone. The owner called this one a
  ghost to prove before it shapes any procedure.
- **The post's "20 ns guaranteed" for the one-wire fix.** That holds only when the next address stays in RAM.
  - Into ROM or the cart, A15 deselects the RAM, and `tCHZ` has no minimum.
  - That leaves the CPU's 10 ns address hold (`tAH`) against its 10 ns data hold.
- **The post's "nothing else can drive the bus while PHI2 is low".** Two parts can, right after their own reads:
  - The ARMSID drives the bus on its chip select alone, from firmware 2.8. The ACE's SID select, IO7B, isn't
    qualified by PHI2.
  - The PICO9918 PRO's 74HC245 turns away from the bus an estimated 35–70 ns after `/CSR` rises.
- **PHI2's layout as the cause.** On the ACE, D5 and D4 are PHI2's two nearest neighbours between the RAM and the
  CPU, for 43 mm. But on the KIM's board no data line runs beside PHI2, and its PHI2 is 145 mm long on a
  100 × 100 mm board, yet it still fails. That rules it out.

**Corrected by the owner:**
- C20 is U5's decoupler. It sits beside U5, its ground pad 8 mm from pin 8, and its VCC reaches pin 16 through 44 mm
  of track. X1 has no capacitor of its own.
- The 500–600 mm unterminated PHI2 tree is the ACE's alone.

### What it means for the decisions (the owner's to rule)

- **The one-wire fix.** K48's one-wire fix in the four Rev 1.1s, the KIM Board 1.1 order (`PLAN.md` P4.0) and the decision
  not to build the KIM Board 1.0 all rest on a fix that hasn't been shown to address the cause. Recommended: hold
  the order until the build-up has run.
- **The BOM's Known issues rows.** Their "5.0 V clean, 5.1 V fails" rests on one session.
- **The Reddit post.** Its mechanism needs correcting.
- **The machine isn't broken.** At 2 MHz, as built, with the worst 74HC00, BASIC and Wizards Lab ran without a glitch.
  The fault needs one exact read shape, which `romreads` produces about a million times per page per run.

### Next: the build-up, in its own procedure

- **The plan.** Start from U1, U7 and U8 with serial (U4, U10, Y1), the clock (X1, U5) and the glue that selects them
  (U11, U14, U16, U19). Add one part back at a time. A part's support chips go in with it: the VDP with U20, the
  banked RAM with U17, U21, U22 and the RAM Patch.
- **Reset.** The ATmega comes out. In its place, a 10k from J18 pin 3 (`RESB`) to pin 2 (VCC) and a button to
  pin 1 (GND).
- **The board as built.** U7's pin 22 goes back in its socket. No scope or VGA is connected, cables are never
  unplugged, the board is never moved, and VCC is logged at TP1–TP2 with every run.
- **A neutral checker, frozen before the first run.** It must:
  - exercise every kind of bus cycle;
  - use seeded random pointers, data and preceding bytes;
  - check every result against AC6502-EMULATOR's output for the same seed;
  - keep raw records, with "unexplained" allowed;
  - run with interrupts off and a fixed length, and count the chances per section;
  - log its build hash;
  - be proven in the emulator against several kinds of injected fault;
  - be reviewed by a fresh agent against these requirements alone.

  The fail rule and the number of runs per step are written down first.
- **Expected, from the KIM: the stripped base fails too.** If it does, the core parts come first: the spare
  Alliance (never fitted), then a second CPU (never tried).
- **Optional first: settle the power-cycle question.** In a setup that fails steadily, do two untouched runs, then
  power off and on touching nothing, twice. Decide beforehand: if the sessions differ by more than about 3× while
  each pair agrees within 1.5×, power cycles matter.
- **At the first step that fails:** an A/B/A, the part out and back in. Then catch a failure in the act: the
  checker triggers the scope when it sees a wrong byte, with probes on D5 at the RAM's pin and at the CPU's pin.
