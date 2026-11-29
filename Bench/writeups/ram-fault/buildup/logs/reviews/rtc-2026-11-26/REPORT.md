> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.
# The RTC review, 2026-11-26

A read-only review by an agent of U18 (DS1511Y+) against the fault: the datasheet (Maxim 19-6820 Rev 10/13, text in
`ds/`), ACE Rev 1.0's netlist (`nets.json`), BIOS 2.2.0 (tag v2.2.0, notes in `bios/`) and the checker. Checked
afterwards by hand: the section-11 gate (`checker.asm:1204–1209`), the run tally by the RTC bit (all 17 runs without
it clean, 42 of 66 with it failed, before sitting 3), and VPF 4.20–4.50 V (datasheet p. 2).

Overtaken the same morning: 0X (no RTC, no section 11) failed on its repeat, so the RTC isn't needed (STEPS.md,
BUILDUP.md A20).

## The headline

- **[Source]** `checker.asm:1204–1280` (SecRtc, section 11) runs only when HW_PRESENT bit 2 is set. Each pass then
  makes 16 rounds of 3 reads and 7 writes at `$8810`/`$8813`. DeviceInit and DeviceFinish (`:1498–1504`,
  `:1517–1521`) also read-modify-write `$880F`.
- **[Source, logs]** Section 11 had 65,536 chances on 0CFRXNC and 0 on 0X. So "the RTC is needed" couldn't be told
  apart from "section 11 is needed".
- **[Source]** The core sums are identical between 0X and 0CFRXNC for the same seed (section 2: `FAFF` with seed A,
  `18D8` with seed B), but each pass is longer, so the core traffic shifts in time.

## Every pin (netlist)

- Pin 1 /PWR: unconnected. Pins 2, 3, 21, 25: no-connect pads (the EDIP has no pins there).
- Pin 4 /RST: `RESB` (U1-40, U2, U3, U4, U6 PC7, U9, J17/J18/J21); the as-built pull-up is the 10k at J18.
- Pin 5 /IRQ: `IRQB` (R4 to VCC, U1-4, U2, U3, U4, J17/J18).
- Pins 6–10: A4–A0. Pins 11–13 and 15–19: D0–D7. Pin 14: GND. Pin 28: VCC.
- Pin 20 /CE: `IO3B` (R31 to VCC, SW69 pin 14), from U19 (74HC138) /Y2: `$8800`–`$8BFF`, not qualified by PHI2.
- Pin 22 /OE: `RB` = U14 pin 8, NAND(RWB, PHI2). Pin 27 /WE: `WB` = U14 pin 11.
- Pin 23 SQW: only to U6 pin 20 (PD6); U6 is out of the small machines.
- Pin 24 KS: through R28 to BT1+. Pin 26 VBAUX: BT1+. BT1 holds a cell, 3.22 V (owner), so neither floats.
- `NMIB` (R3, U1-6, U6 PD7, J17/J18): U18 isn't on it.

## Bus contention

- **[Datasheet p11, Table 1]** Outputs are high-Z whenever /CE is high; on a RAM read A15 is 0, so U19 is disabled
  and /CE is high.
- **[Datasheet p3]** tCEZ and tOEZ 25 ns max; tCEL and tOEL 5 ns min; tOEA 35 ns; tAA and tCEA 70 ns.
- **[Inference]** At 2 MHz a U18 read lets go of the bus within 25 ns of RB rising, about 225 ns before the next RB
  fall: it can't reach into the next cycle's read. Section 11 has never failed.

## Loading

- **[Datasheet p6]** CIN 10 pF max; CIO 10 pF max. **[p2]** Leakage ±1 µA.
- **[Netlist]** RB loads: U14-8 (driver), U7-22, U8-22, U15-24, U18-22, J21-8. WB loads: U14-11 (driver), U7-27,
  U13-10, U13-13, U15-29, U18-27, J21-10.
- **[Inference]** Up to 10 pF on RB, roughly 0.5–1 ns on a 74HC00 edge; a later RB rise keeps the RAM driving longer,
  the wrong direction for a release fault. Nothing in the datasheet singles out D4 or D5.

## The BIOS (v2.2.0)

- KernalInit calls ProbeRTC (`Kernal.asm:953`) every boot (`:2579–2623`): clears BME and CS in Control B, writes `$A5`
  to NVRAM byte 0 and reads it back; if found, sets HW_RTC, freezes (TE=0), writes the month register with E32K=1,
  BB32=0, EOSC=0, thaws (TE=1), and restores NVRAM byte 0.
- Nothing refers to the alarm, watchdog or Control A registers. At power-up EOSC, E32K, TIE, KIE, WDE and WDS are 0
  (datasheet p13), and the read-modify-writes keep them so: the oscillator runs, SQW is off, no interrupt or reset
  source is enabled.
- HW_RTC is read only by the NVRAM and TIME/DATE commands. The IRQ handler (`:4201`) serves only the ACIA and VIA;
  the NMI handler (`:4085`) is `rti`.

## Watchdog, alarms, the running clock

- The watchdog registers aren't initialised, but with WDE=0 a timeout reaches no pin; alarms reach /IRQ only with
  TIE=1. The checker runs with interrupts masked (`checker.asm:211`), and NMIs were 0 in every run. A /RST would
  show as a reset, not a silent bit flip.
- The crystal and oscillator are inside the module; only SQW carries the clock out, and the BIOS turns it off. E32K
  is 0 at every power-on, so SQW runs at 32.768 kHz until the BIOS probe turns it off.

## Power

- **[Datasheet p2]** 15 mA active, 5 mA standby; VCC 4.5–5.5 V; power-fail trip 4.20–4.50 V. Below the trip it
  deselects, and /RST stays low 35–200 ms after recovery (p11–12, p6). It switches to battery only below about 3 V.
- At 4.75 V the margin to the highest trip is 0.25 V; a trip resets the CPU, which the runner reports as a reset.
- Aside: `6502-ACE/REVISIONS.md:110` calls 4.6 V "inside the DS1511Y's power-fail range"; by p2 it's above it.

## Proposed tests (none run)

- T1: `POKE 781,16` at BASIC before LOAD/RUN on 0CFRXNC, so the checker skips section 11 (`--hw 10`).
- T2: SW69 position 3 open with U18 seated (selects off; SQW then free-runs).
- T3: RB's delay after PHI2 on the scope, U18 in and out; or 10 pF C0G from socket pin 22 to 14 on 0X.
- T4: PEEK the RTC's registers (34821, 34831, 34830) to confirm the BIOS's set-up and the battery flags.
- T6: swap in the RTC Card's DS1511Y.

| Mechanism | Status | Test |
|---|---|---|
| U18 drives the bus in a RAM read | Ruled out on paper | T2 |
| SQW toggling during a run | Ruled out if the month write took | T4, scope on pin 23 |
| /IRQ from alarm, watchdog or KS | Ruled out (sources off, SEI, 0 NMIs) | T4 |
| /RST from watchdog or power-fail | Can't be silent (it would reset) | The runner's outcome |
| Section-11 traffic | Plausible (moot after 0X failed) | T1 |
| Load on RB/WB | Plausible, unproven | T3 |
| Leakage on D0–D7 | Ruled out | — |
| Floating KS/VBAUX | Ruled out (BT1 holds a cell) | — |
| Out-of-spec module | Can't tell | T6 |
