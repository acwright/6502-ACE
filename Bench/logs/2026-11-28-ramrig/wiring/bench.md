# RAMRIG wiring: the bench, as the owner reported it

The rig built from RAMRIG.md's *The rig* tables, in five stages. Each stage ends with a check. The agent sends one
stage at a time.

**Where the bench stood at the start (owner, 2026-11-28):**
- The ACE was as SCOPEROM's L8 left it: the Alliance 2303 in U7, the 74HC00 `54AG5VM G4` in U14, and the second
  W65C02S in U1.
- The Alliance 2625, the Hitachi HM62256LP-70 and the 74HCT00 were off the board.
- Nothing had been flashed to the Mega.

**The firmware, checked before the wiring (agent, 10:26 UTC):** every `build/<build>/ramrig.hex` matches the SHA-256 in
`ramrig/PROOF.md`:
- normal `ea83bbb4…`
- inject `64df6faf…`
- fixed `18909aab…`
- alternate `33116c7c…`

**The layout the stages use.** The breadboard's centre gap runs left to right, and both chips straddle it with the
notch to the left. So pin 1 is at the lower left, and the far row runs back from the last pin:
- **The RAM:** pins 1–14 in columns 10–23 on the near side, and pins 28–15 in columns 10–23 on the far side. Pin 28
  (VCC) is at column 10 on the far side, and pin 14 (GND) is at column 23 on the near side.
- **The 74HC00:** pins 1–7 in columns 30–36 on the near side, and pins 14–8 in columns 30–36 on the far side. Pin 14
  (VCC) is at column 30 on the far side, and pin 7 (GND) is at column 36 on the near side.

## Stage 1: the supply rails and the capacitors

- Sent 10:27 UTC.
- **Done (owner):** 4.97 V on the breadboard's rails after power-on, with no chips in. The owner has plenty of
  breadboard experience, so the later stages are written tersely.
## The flash (agent, 10:47 UTC, no chips in)

- **The upload:** the owner said the Mega was plugged in. `make flash-normal PORT=/dev/cu.usbmodem112301` from
  `ramrig/`, after `make -n` showed that it would only run avrdude.
  - The hex's SHA-256 was `ea83bbb4…`, as in PROOF.md.
  - The device signature was `0x1e9801` (ATmega2560).
  - avrdude wrote 5,716 bytes and verified all 5,716.
- **The banner:** `riglog.py` ran for 9 s, logging to the scratchpad rather than the session log. The rig answered
  `RR normal start v1.0` at 10:47:24.9 UTC, so the normal build starts. The 74HC00 and the RAM weren't in, so there was
  no status line to read.

## Stage 2: the 74HC00, borrowed from the ACE's U14

- Sent. The owner was wiring stage 2 while the flash ran.
- **The borrow (ruling 2), 2026-11-28:** the owner powered the ACE off and pulled U14, the TI SN74HC00N
  `54AG5VM G4`, for the rig. **It goes back in U14 when the rig's runs are done.** Until then, the ACE's U14 socket is
  empty.
- **Done (owner):** stage 2 wired and checked.

## Stage 3: the RAM (the Hitachi, for the bench check), with /CE, /OE and /WE

- Sent. The Hitachi HM62256LP-70 `JAPAN 0432 03225993` (markings as in SCOPEROM L2's summary) goes in for the bench
  check.
- **Done (owner):** stage 3 wired and checked.

## Stage 4: A0–A15 and D0–D7

- Sent.
- **Done (owner):** stage 4 wired and checked.

## Stage 5: PA0's stand-in and the probe points

- Sent. One wire: D51 to column 40 on the near side, as the CH4 point. D50 (PB3) isn't used; the firmware leaves it an
  input with the pull-ups off.
- **The probe points:**

  | Channel | Signal | Tip | Ground |
  |---|---|---|---|
  | CH1 | `PHI2` | 74HC00 pin 10 | 74HC00 pin 7 |
  | CH2 | D5, the "CPU end" | the Mega's header A5 (PF5) | the Mega's GND |
  | CH3 | D5 at the RAM | RAM pin 17 | RAM pin 14 |
  | CH4 | PA0's stand-in | D51's column | the − rail |
- **Done (owner):** stage 5 wired and checked. **The wiring is complete.**
