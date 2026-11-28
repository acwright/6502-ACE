# L6: the bench, as the owner reported it

- **The change, with the power off:** the 74HCT00 `18ANHYM G4` in U14. The Alliance 2303 is back in U7, and CH2 and
  CH3 are back on D5 (U1 pin 28, U7 pin 17). L5, the return after L4, was skipped (owner, 2026-11-27): L4 failed.
- **The first start was void** (`../L6-VOID-no-heartbeat/`): the 2303 was seated one pin down and the loop never ran.
  It was powered so for about 3 minutes. The owner reseated it.
- **2026-11-27, just before 21:34:42 UTC (the first heartbeat):** powered on by the owner after the watcher was
  waiting (A22).
- **VCC at TP1–TP2 after power-on:** 5.16 V (owner's meter). PHI2's high level in the first captures read
  5.096–5.128 V.
- **Probe check (agent):** D5 at U1 and at U7 agree on 61 of 61 cycles in references 1–4, and PA0 falls 13.9–14.2 ns
  after the strobe's write cycle. References 2–4 match L2's D5 pattern cycle for cycle. So after the misseating, the
  bus reads the 2303's bytes correctly in these windows.
- **Reference 1 (the first pass after power-on)** differs from L2's and L4's first passes at two cycles, 16 apart.
  Not a fault: the references after it match.
  - **Which cycles (decoded while planning RAMRIG, ~23:05 UTC):** the D5 pattern of the reset code's copy loop fixes
    them as the dummy (4th) cycle of `sta $0200,x`, for the last two bytes copied (`$024E`, `$024F`). D5 read 0 there
    in L2 and L4, and 1 here.
  - **What that cycle reads:** Harte's per-cycle W65C02S records have it re-read the operand's high byte, `$02` from
    ROM, which would read D5 = 0 every time. A 1 here means this W65C02S read something else, most likely the target
    RAM byte, whose power-up contents differ from chip to chip. That's a guess from one capture.
- **2026-11-27, 22:16:43 UTC:** the first miss (capture 21), 40.75 min into the watch: "other" class, so not D5.
  The owner heard the alert; the agent silenced it at 22:19:26 UTC, and the watcher keeps capturing until 20 misses
  or 22:35:58 UTC (60 minutes).
- **Capture 21 on D5 (a correct bit here):** D5 is 1 at the read (5.16 V at U1, 5.18 V at U7), as are the six earlier
  reads of `$3C` in the window. All seven bring D5 up at 27–28 ns (U1) / 27 ns (U7) after PHI2's rise, and the loop
  code's `$BF` at 26–28. On this chip with the 74HCT00, the failing read's D5 moves no differently from the good reads.
- **22:35:59 UTC:** the 60-minute limit, with 1 miss; the new limit alert sounded after the silenced miss alert, as
  designed. Acknowledged at 22:36:48 UTC; the 10 end references were taken with the power on.
- **At the evaluation:** VCC 5.16 V at TP1–TP2 (owner's meter); J9 only PB4 low (DMM, the owner). The one miss was
  D4 alone.
- **Result:** fail, so the 74HCT00 doesn't stop it (A21). 1 miss, on D4.
- **The bit:** in L1 the 2303 missed on D5 only. D4 isn't new for this chip: the record has it failing on D4 in the KIM
  and on D5 then D4/D3 on the ACE in the build-up (the whole-record review, 2026-11-27), all before today's
  misseating.
