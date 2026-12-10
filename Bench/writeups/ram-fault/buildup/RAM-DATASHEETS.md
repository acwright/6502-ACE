> **Archived 2026-11-28.** Its findings are now in AC6502-ACE `Bench/ALLIANCE-RAM.md` (*What the datasheets say*, and H1–H8 under *Kept for later*), cited to the legs' logs in `Bench/logs/2026-11-27-scoperom/`.
# RAM-DATASHEETS: the RAM datasheets against the read fault

**Status: an analysis for the owner, 2026-11-27.** It reads three datasheets against SCOPEROM's 2 MHz record and its raw
captures. It changes no other file. Every idea that goes beyond the sheets and the logs is labelled a hypothesis (H1–H8)
and has a test. No cause is claimed.

**In short:**
- **The sheets allow the output to do anything between `/OE` falling and tOE.** After tOE they promise the stored
  byte until the address or `/OE` changes. Every miss holds a wrong value from about 38 ns to PHI2's fall at 250 ns,
  which is far outside the Alliance's sheet. The ACE meets every read-timing limit in the sheets by 170 ns or more.
  `romreads` also failed with `/OE` held low through the read (the one-wire fix, SCOPE.md result 11), so the fault
  doesn't need `/OE` to fall at PHI2's rise.
- **The ACE breaks one printed condition of the Alliance's.** Its write-cycle note says `CE#` must be high during
  all address transitions. On the ACE, `/CE` is A15, so it stays low across every RAM-to-RAM address change,
  `$003B` to `$003C` included. The Hitachi sheets have no such note.
- **Both chips switch their outputs on at the same moment on the ACE** (about 21–22 ns after PHI2 rises). The Hitachi's
  1s then rise about three times more slowly. The sheets specify output drive only at DC.
- **On the Alliance, good reads near a miss pass through a wrong level** (the *fall-back*, section 3) and recover at
  39–43 ns. On the D0 misses, the bit takes the same path and doesn't recover. No reference capture of any leg shows a
  fall-back, so the Hitachi's references can't be compared on this point.
- **The Hitachi chip has no exact datasheet.** `hm62256b.pdf` has its 70 ns grade under another name. Jameco's
  `82472.pdf` is the original HM62256 (no letter), whose fastest grade is 85 ns. The Hitachi conclusions here rest on
  figures the two sheets share, or on the ACE's own measurements.

## 1. The parts and the sheets

### The Alliance AS6C62256

- **The chips:** AS6C62256-55PCN, date code 2303 (lot CU35010B0862G) and 2625 (lot CU38037B05W1G). By the sheet's
  ordering code (p. 12): -55 is 55 ns, P a 28-pin 600-mil plastic DIP, C commercial (0–70 °C), N lead-free.
- **The sheet:** `AS6C62256-23-March-2016-rev1.2.pdf`, Alliance Memory, Rev 1.2, 23 March 2016. Every page header still
  says "February 2007", Rev 1.0's date.
  - The revision history (p. 1) lists only changes to the standby and data-retention currents (2013, 2016) and the
    company's address. The timing and DC limits are the 2007 figures.
  - Its text matches the copy already in the record (`logs/reviews/ratings-2026-11-26/txt/as6c62256.txt`).
- **How far it fits:** it names the exact part. Read as year and week, the date codes put the chips in 2023 and 2026,
  seven and ten years after the sheet's last revision. The sheet can't say whether the die has changed since 2007.
- **Page numbers** in this report are the PDF's. The printed "Page N of 12" is one less.

### The Hitachi HM62256LP-70

- **The chip's markings** (L2/bench.md): HM62256LP-70, JAPAN 0432, 03225993.
- **What the markings say,** by the Hitachi naming both sheets use:
  - **L:** the low-power version, the one with the battery-backup standby limit (ISB1).
  - **P:** a 600-mil 28-pin plastic DIP.
  - **-70:** 70 ns, by the usual reading. Neither Hitachi sheet writes a speed as two digits like this. The B family uses
    -5, -7 and -8 (55, 70 and 85 ns), and the plain family -8, -10, -12 and -15 (85 to 150 ns). The B family's 70 ns
    DIP is named HM62256**B**LP-**7**.
  - **0432:** a date code. Read as year and week, that's 2004, week 32, which is later than both sheets.
- **Sheet 1, `hm62256b.pdf`:** Hitachi, HM62256B Series, ADE-203-135F (Z), Rev 6.0, 13 November 1997. A 0.8 µm Hi-CMOS
  part in 55, 70 and 85 ns grades. The record's copy came from a third-party mirror (`gatesim/ds/SOURCES.txt`). The
  owner's search found no other sheet that lists a 70 ns grade.
- **Sheet 2, `82472.pdf`:** the sheet Jameco links for its part 82472, the HM62256LP-70 the owner bought.
  - **Its contents:** a Jameco cover page, then 14 scanned pages of a Hitachi data book (book pp. 269–282), "HM62256
    Series", "32768-word × 8-bit High Speed CMOS Static RAM".
  - **Its status:** headed "Maintenance only", with the note "This device is not available for new application". It has
    no revision number and no date.
  - **Its grades:** 85, 100, 120 and 150 ns (HM62256LP-8 to -15). There is no 70 ns grade.
  - **What it is:** the original HM62256, without a letter. It isn't a modern sheet. GATESIM.md records a 1993 Hitachi
    SRAM data book that lists HM62256LP-8 to -15 only; this may be from that book, but its pages don't say.
- **How far either can be trusted for this chip:**
  - Neither sheet names it. Sheet 1 has its speed grade under another name. Sheet 2 has its name but no 70 ns grade.
  - The two sheets describe different dies. Their block diagrams send different address pins to the column decoder:
    A0–A2, A9–A11 in the B part (sheet 1, p. 4), and A0–A4, A10 in the plain part (sheet 2, book p. 270).
  - So the Hitachi figures are "probably close, not confirmed for this chip". This report marks each one **both** where
    the two Hitachi sheets agree, and **B only** or **plain only** where they don't. The Hitachi's own measured timing
    on the ACE (section 3) is the check on both.

## 2. The parameters

Read timing for each chip's grade: the Alliance -55, the B sheet's -7 column (70 ns, the marking's grade) and the plain
sheet's -8 column (85 ns, its fastest). Times in ns.

| Parameter | Alliance -55 (p. 5) | Hitachi B -7 (p. 7) | Hitachi plain -8 (book p. 273) | Hitachi sheets |
|---|---|---|---|---|
| tRC, read cycle, min | 55 | 70 | 85 | by grade |
| tAA, address access, max | 55 | 70 | 85 | by grade |
| tACE / tACS, chip enable access, max | 55 | 70 | 85 | by grade |
| tOE, `/OE` to output valid, max | 30 | 40 | 45 | **differ** |
| tOH, output hold from address change, min | 10 | 5 | 5 | both |
| tCLZ, `/CE` to output on, min | 10 † | 10 | 10 | both |
| tOLZ, `/OE` to output on, min | 5 † | 5 | 5 | both |
| tCHZ, `/CE` to output off | max 20 †, no min | 0–25 | 0–30 | min 0 both |
| tOHZ, `/OE` to output off | max 20 †, no min | 0–25 | 0–30 | min 0 both |

† "Guaranteed by device characterization, but not production tested" (p. 5). The Hitachi's on and off times are
"sampled and not 100% tested" (B p. 8 note 2). The Alliance measures its on and off times into 5 pF, at 500 mV from
the steady level (p. 6 note 4). The B sheet defines its off times as "open circuit conditions", not as voltage levels
(p. 8 note 1). The plain sheet says neither.

**The test conditions behind those times:**

| Condition | Alliance (p. 4) | Hitachi B (p. 7) | Hitachi plain (book p. 272) |
|---|---|---|---|
| Input levels | 0.2 V to VCC − 0.2 V | 0.8 V to 2.4 V | 0.8 V to 2.4 V |
| Input rise and fall | 3 ns | 5 ns | 5 ns |
| Timing reference | 1.5 V | 1.5 V | 1.5 V |
| Output load | 50 pF + 1 TTL, IOH/IOL −1/2 mA | 1 TTL + 100 pF with scope and jig (-7, -8; 50 pF for -5) | 1 TTL + 100 pF with scope and jig |
| VCC for the AC limits | **not stated** | 5.0 V ± 10% | 5 V ± 10% |

**DC limits:**

| Parameter | Alliance | Hitachi B | Hitachi plain | Hitachi sheets |
|---|---|---|---|---|
| VCC | 2.7–5.5 V, typ 3.3 V (p. 4) | 4.5–5.5 V, typ 5.0 V (p. 5) | 4.5–5.5 V, typ 5.0 V (book p. 271) | both |
| VIH | min 2.4 V; max VCC + 0.5 V, or VCC + 3.0 V for under 10 ns (p. 4 note 1) | min 2.2 V; max VCC + 0.3 V | min 2.2 V; max 6.0 V | min both |
| VIL | max 0.6 V; min −0.5 V, or −3.0 V for under 10 ns (note 2) | max 0.8 V; min −0.5 V, or −3.0 V for a pulse half-width ≤ 50 ns | max 0.8 V; min −0.5 V, or −3.0 V for ≤ 50 ns | both |
| Absolute maximum, any pin | −0.5 to 7.0 V (p. 3) | −0.5 to VCC + 0.3 V, 7.0 V at most (p. 5) | −0.5 to 7.0 V (book p. 271) | **differ** |
| Input leakage | ±1 µA | 1 µA | 2 µA | differ |
| VOH | ≥ 2.4 V at −1 mA (typ 3.0 V, at 3.3 V) | ≥ 2.4 V at −1.0 mA (p. 6) | ≥ 2.4 V at −1.0 mA (book p. 272) | both |
| VOL | ≤ 0.4 V at 2 mA | ≤ 0.4 V at 2.1 mA | ≤ 0.4 V at 2.1 mA | both |
| Input capacitance, max | 6 pF (p. 4) | 8 pF (p. 6) | 6 pF (book p. 272) | **differ** |
| I/O capacitance, max | 8 pF | 10 pF | 8 pF | **differ** |
| Current, selected, inputs still | not given | 15 mA max at TTL levels | 15 mA max | both |
| Current at the minimum cycle | 45 mA max | 60 mA max | 70 mA max | differ |
| Current at a 1 µs cycle | 10 mA max, CMOS levels | 15 mA max | 15 mA max | both |
| Standby, `/CE` ≥ VCC − 0.2 V | 15 µA (C grade) | 100 µA (L) | 100 µA (L) | both |

The Alliance's capacitances are "guaranteed by device characterization, but not production tested"; the Hitachi's are
"sampled". The Alliance's typical figures are at its typical VCC of 3.3 V (p. 4 note 5), though its features page
quotes typical currents at 3.0 V (p. 2).

**How the sheets describe the read:**

| | Alliance | Hitachi B | Hitachi plain |
|---|---|---|---|
| Read waveforms | Read cycle 1, "Address Controlled": "Device is continuously selected OE# = low, CE# = low" (p. 6 note 2). Read cycle 2, "CE# and OE# Controlled", with note 3: "Address must be valid prior to or coincident with CE# = low; otherwise tAA is the limiting parameter" | Waveform (1), `CS` and `OE` controlled; (2), address controlled, `CS` = `OE` = VIL; (3), `CS` controlled with `OE` = VIL (pp. 9–10) | The same three (book pp. 273–274) |
| What the output does from turn-on to valid | Cross-hatched: undefined (p. 6) | Cross-hatched (p. 9) | Cross-hatched (book pp. 273–274) |
| Must `/CE` toggle? | No: "Fully static operation" (p. 2) | No: "Completely static memory — No clock or timing strobe required" (p. 1) | No: the same words (book p. 269) |
| Address transitions | Write-cycle note 1: "WE#, CE# must be high during all address transitions" (p. 7) | No such note | No such note |
| Block diagram | Decoder, array, column I/O, I/O data circuit and a "control circuit" (p. 2) | Adds a "Timing Pulse Generator" and "Read/Write Control", fed by `CS` and `WE` (p. 4) | No timing block (book p. 270) |
| Curves | None | None | Access time against VCC, temperature and load; input thresholds and output current against VCC and level (book pp. 278–282) |

## 3. The ACE's timing against the limits

### The read under test

Times are from PHI2's rise in cycle 4 of the loop, the read of `$003C` (SCOPEROM.md, *The ROM*). One cycle is 500 ns.

| When | What happens | Source |
|---|---|---|
| −250 ns | PHI2 falls, ending the read of `$003B` (`$00`) | |
| about −247 ns | `RB` (the RAM's `/OE`) rises: 2.7–2.8 ns after PHI2 at 1.4 V, 5.1 ns at 2.5 V, with this 74HC00 (`54AG5VM G4`) | SCOPE.md result 13 |
| −240 to −220 ns | The address changes from `$003B` to `$003C`, so A0, A1 and A2 change. `/CE` (A15) stays low | W65C02S tAH ≥ 10 ns, tADS ≤ 30 ns (Table 6-3, p. 25) |
| | `/CE` has been low since cycle 10 of the previous loop, about 5.2 µs before PHI2's rise: eleven RAM cycles in a row | SCOPEROM.md cycle table |
| 0 | PHI2 rises | |
| about 10 ns | `/OE` falls. **Not measured.** The brief puts it at about 10 ns. The 74HC00's sheet allows up to 18 ns at 4.5 V and 25 °C, and 23 ns at 85 °C | TI SCLS181H §6.7, p. 6 |
| 240 ns | The CPU needs valid data from here | W65C02S tDSR ≥ 10 ns |
| 250 ns | PHI2 falls; the CPU latches the data | |
| 260 ns | The CPU's hold time ends | W65C02S tDHR ≥ 10 ns |

### The margins, by the sheets

The worst case takes `/OE`'s fall at 23 ns and the address at −220 ns.

| Limit | Alliance | Hitachi B -7 | Hitachi plain -8 | The ACE allows | Margin (Alliance / B / plain) |
|---|---|---|---|---|---|
| tRC min | 55 | 70 | 85 | 500 ns per address | 445 / 430 / 415 ns |
| tAA max | 55 | 70 | 85 | 460 ns, from −220 to 240 ns | 405 / 390 / 375 ns |
| tACE / tACS max | 55 | 70 | 85 | `/CE` low for about 5 µs | not the limit |
| tOE max | 30 | 40 | 45 | 217 ns, from 23 to 240 ns | 187 / 177 / 172 ns |
| tOLZ min | 5 | 5 | 5 | the bus has had no driver since about −227 ns | no overlap |
| tOHZ max, after the read | 20 | 25 | 30 | the next driver is the ROM, from cycle 5's PHI2 rise at 500 ns | ≥ 215 ns |
| Output hold after PHI2 falls | `RB` delay + no minimum | `RB` delay + 0 | `RB` delay + 0 | the CPU needs 10 ns | not guaranteed by any sheet (about 3 ns, from `RB`'s measured delay) |

- **Every limit that bears on the fault is met by 170 ns or more,** for all three sheets. The ACE's read is
  limited by tOE, since the address has been stable for more than 200 ns when `/OE` falls.
- **The hold after PHI2's fall** is the SCOPE.md evaluation's point: bus charge carries it. It isn't this fault, because
  every probed miss read R1: the wrong value is driven before PHI2 falls.

### The DC levels

| RAM pins | Driven by | The driver's levels | Alliance needs | Hitachi needs (both) | Margin, Alliance / Hitachi |
|---|---|---|---|---|---|
| A0–A14, A15 (`/CE`), D0–D7 on writes | W65C02S (U1) | ≥ VDD − 0.4 V (4.76 V) at −700 µA; ≤ 0.4 V at 1.6 mA (Table 6-2, p. 24) | ≥ 2.4 V, ≤ 0.6 V | ≥ 2.2 V, ≤ 0.8 V | high 2.36 / 2.56 V; low 0.2 / 0.4 V at the CPU's full rated current |
| `/OE` (`RB`), `/WE` (`WB`) | 74HC00 U14 (the 74HCT00 in L6) | ≥ 4.4 V, ≤ 0.1 V at 20 µA, at 4.5 V | as above | as above | high 2.0 / 2.2 V; low 0.5 / 0.7 V |
| The CPU's D0–D7, on reads | the RAM | ≥ 2.4 V at −1 mA; ≤ 0.4 V at 2 mA | (the CPU needs ≥ 3.61 V and ≤ 1.55 V: 0.7 and 0.3 × 5.16 V) | | **not guaranteed for a high:** 2.4 V is below 3.61 V |

- The RAM inputs draw at most 1–2 µA, so the real levels sit near the rails. The scope shows driven highs of
  5.1–5.2 V and lows near 0 V on D5 and D0.
- No RAM sheet promises a level the W65C02S reads as a 1. Both chips reach it on the ACE: the Hitachi is at 5.07 V by
  80 ns.

### The measured timing: the check on the sheets

**From every reference capture,** recomputed here from the raw capture files with
`watch.py`'s `volts()` and `crossings()`. Each figure counts the cycles where the probed line (D5, or D0 in L4b) was
driven low in the cycle before and high in this one, timed from PHI2's 2.5 V rise. The pin figures are at the RAM's
pin unless marked. CH2 (U1 pin 28) and CH3 (U7 pin 17) stay on D5 in L1, L2 and L4.

| | Alliance 2303 (L1) | Alliance 2625 (L4) | Hitachi (L2) |
|---|---|---|---|
| Rising reads measured | 1,189 | 944 | 1,279 |
| The output starts: first 0.5 V crossing, median (range) | 20.8 ns (19.9–22.3) | 21.3 ns (20.5–28.7) | 22.1 ns (20.8–30.5) |
| First 1.5 V crossing, the sheets' reference level, median (range) | 23.5 ns (22.6–26.9) | 24.1 ns (23.4–36.6) | 35.0 ns (33.0–37.6) |
| From 1.0 V to 3.0 V, median | 6.8 ns | 7.1 ns | 20.3 ns |
| `$3C` read of `$FE`, 2.5 V, CPU pin / RAM pin | 27.0–27.8 / 24.9–26.2 ns | 27.4–28.2 / 25.7–27.2 ns | 41.2–42.1 / 41.2–42.1 ns |
| `$BF`, the loop code, 2.5 V | 27.1–28.1 / 25.1–26.7 ns | 27.7–28.5 / 25.9–27.7 ns | 42.3–43.1 / 42.2–43.2 ns |
| `$F6`, the loop code, 2.5 V | 27.0–28.3 / 26.4–27.1 ns | 27.6–28.8 / 27.0–28.1 ns | 43.1–44.2 / 43.0–44.0 ns |
| Full level | overshoots to about 6.2–6.5 V at the probe, 46–50 ns | the same | 4.38 V at 60 ns, 5.07 V at 80 ns, 5.21 V at 100 ns (one read) |
| A fall-back of more than 1 V | none | none | none (the largest 0.15 V) |

- **These agree with the figures already worked out** for L1, L2 and L4 (`$3C`, `$BF` and `$F6`). The `$F6` row leaves out the
  first pass after power-on, whose window holds CPU writes at those places.
- **The two chips turn their outputs on at nearly the same moment,** about 21–22 ns after PHI2 rises. The Hitachi's
  1s then rise about three times more slowly. At 2.5 V they arrive 14–16 ns after the Alliance's; at 1.5 V, about 11 ns
  after. So on this bus the difference is the output's drive, not when it turns on.
- **On the Alliances the RAM's pin leads the CPU's by about 1–2 ns; on the Hitachi they agree within 0.3 ns.**
  Channel skew isn't measured (SCOPE.md), so this is a hint at the edge rates, not a finding.

**Against the sheets,** with `/OE` taken at 10 ns (and 3–18 ns in brackets):

| | Measured, PHI2 to 1.5 V (median) | So `/OE` to 1.5 V | tOE max | Inside? |
|---|---|---|---|---|
| Alliance 2303 | 23.5 ns | 13.5 ns (5.5–20.5) | 30 ns | yes |
| Alliance 2625 | 24.1 ns | 14.1 ns (6.1–21.1) | 30 ns | yes |
| Hitachi | 35.0 ns (latest 37.6) | 25.0 ns (17.0–32.0); latest 27.6 ns (19.6–34.6) | B -7: 40 ns; plain -8: 45 ns | yes, under both sheets |

- **Which Hitachi sheet fits better:** both bound the measurement, and neither is contradicted. The chip runs well
  inside the B sheet's 40 ns and the plain sheet's 45 ns, so its tOE can't tell the two apart. Its output starts to move
  about 12 ns after `/OE` (median, with `/OE` at 10 ns), which fits both sheets' 5 ns minimum.
- **Only the plain sheet hints at the slow edge.** Its curve of output-high current against output voltage (book
  p. 281) falls from about 1.4 at 1.8 V to about 0.55 at 3.4 V, normalised. That fits an edge that slows as it rises,
  as measured. The B sheet has no curves.
- **The marking points the other way:** -70 fits the B family's 70 ns grade, which the plain family doesn't have.
  Test C3 (section 5) measures the chip's address access time, which would separate a 70 ns part from an 85 ns one.

### The windows before misses: the fall-back

The scope shows a shape that no reference capture has. Call it a **fall-back**: the line rises toward 1, falls back by
more than 1 V, then rises again.

**What it looks like** (L4 capture 12, the good `$3C` read 16 cycles before a miss, D5, 4 ns samples):

| ns after PHI2 rises | 19.5 | 23.5 | 27.5 | 31.5 | 35.5 | 39.5 | 43.5 | 47.5 |
|---|---|---|---|---|---|---|---|---|
| CPU pin (V) | 0.05 | 0.05 | 2.10 | 1.86 | 0.64 | 1.47 | 3.38 | 5.29 |
| RAM pin (V) | 0.05 | 1.03 | 1.97 | 0.89 | 1.23 | 1.52 | 4.23 | 4.62 |

**Where it shows** (RAM pin, every rising read in every capture):
- **Reference captures:** none, in every leg (L1 1,189 rising reads; L2 1,279; L4 944; L4b 1,455; L6 1,318; L8 1,317).
- **The windows before misses:**
  - L4: 152 of 874;
  - L4b, on D0: 6 of 92;
  - L8: 41 of 707;
  - L1: 0 of 74;
  - L6: 0 of 43.

  These counts describe each leg. They aren't compared across a change.
- **Which reads:** only two places in the 16-cycle loop.
  - The `$3C` read: L4 97 of 154, L4b 5 of 13, L8 27 of 72.
  - The `$F6` read (`$021A`): L4 55 of 209, L4b 1 of 8, L8 14 of 126.
  - Never the `$BF` read (`$0215`): L4 0 of 172, L8 0 of 126.
  - The address changes before them differ: A0–A2 for `$3C`, A0–A1 for `$F6`, A0 alone for `$BF`. That is a pattern
    in three reads, not a finding.
- **It varies from read to read.** Within one window, reads of the same byte at the same address, 16 cycles apart, can
  differ. In L4 capture 31, four of the six earlier reads rise late (40.6–40.9 ns at the RAM's pin) and two rise early
  (27.5–27.7 ns).

**On the failing reads:**
- **Where the probed bit was right,** it rose without a fall-back on all 26 failing reads (L4 19, L8 6, L6 1), at
  26.6–28.8 ns.
- **D0's wrong 0s (L4b):** the failing read and the good read 16 cycles before it follow the same path until about 38 ns.
  Both rise at 22–28 ns and fall back at 29–36 ns. The good read rises again at about 40 ns; the failing read stays
  low until PHI2 falls.
- **D5's wrong 1s (L1, L4, L8):** the line stays near 0 V until about 28 ns. It crosses 2.5 V at 33.8–38.1 ns at the
  RAM's pin and 37.0–38.4 ns at the CPU's, and stays high.
- **The good reads of a 0 bit** in the D5 windows peak at only 0.59–0.93 V at the RAM's pin (0.78–1.27 V at the CPU's)
  as the other lines rise. A wrong 1 appears only on misses.

**A correction to the record** (this report doesn't edit those files):
- **L8.** L4b/bench.md's *Timing* row and L8/bench.md say the good reads before L8's D4 misses "split: 16 at 28–29 ns
  and 20 at 40–41 ns". Those are crossings at the CPU's pin. At the RAM's pin all 36 crossed 2.5 V at 38.9–40.2 ns.
  The 16 early ones are fall-backs whose first rise reached 2.5 V at the CPU's end only. In L8 capture 40, the CPU's pin
  read 2.55 V at 29.1 ns while the RAM's read 0.93 V; both were back near 1 V by 33–37 ns and up again by 41–45 ns.
- **L4.** L4's "spike at 29–30 ns, then the rise at 42" (5 reads) is the same shape. L4's five reads "at 28–29 ns" are
  real early rises at both pins.

## 4. Findings that bear on the fault

Each finding gives the sheet's line, the record's observation, and what follows from the two. None is a cause.

**F1. The ACE's read mixes the sheets' two read cycles, and the sheets allow it.**
- *The sheets:* read cycle 1 has `/CE` and `/OE` held low and the address changing (Alliance p. 6 note 2; Hitachi
  waveform (2), B p. 9 and book p. 274). Read cycle 2 gates the output with `/OE` and `/CE`. The Alliance's note 3 says
  that if the address changes after `CE#` falls, "tAA is the limiting parameter". So an access timed from the address
  change while `/CE` is already low is expected. No sheet requires `/CE` to toggle.
- *The ACE:* `/CE` stays low for about 5 µs before the read under test, the address changes while `/OE` is high, and
  `/OE` then pulses. That is read cycle 1 for the address and read cycle 2 for the output.
- *So:* each parameter applies piecewise, with tAA from the address change and tOE, tOLZ and tOHZ from `/OE`. tOE is
  the limit here, and the margin is at least 172 ns.

**F2. The sheets don't define the output between turn-on and tOE. After tOE they promise the stored byte.**
- *The sheets:* all three draw the output cross-hatched from tOLZ to tOE, so it is undefined. They promise neither the
  old byte nor the new one, nor a single transition. "Previous Data Valid" appears only in read cycle 1, and only for
  tOH after an address change with `/OE` low. After tOE (tAA and tACE having long passed), the output is "Data Valid"
  until tOH after the next address change or until `/OE` rises.
- *The record:* D0 right at 28 ns and wrong from 33–36 ns; D5's wrong 1 from 33–38 ns. With `/OE` at about 10 ns, the
  Alliance's tOE ends at about 40 ns. Both events start inside that window, and the wrong value is then held to 250 ns.
- *So:* the transient is within the sheet. The held value isn't. Every miss is outside what the Alliance's sheet
  promises, provided the ACE meets the sheet's conditions (F3).

**F3. The ACE meets the Alliance's conditions, except one printed note whose meaning is unclear.**
- *Met:* VCC 5.13–5.16 V against 2.7–5.5 V. The DC input levels, with the margins in section 3. Every timing limit, by
  at least 172 ns.
- *Unknown:* the bus load against the 50 pF test load (F8); the edges and ringing at the RAM's inputs, which were never
  probed; the chip's temperature, which isn't recorded.
- *Broken as printed:* write-cycle note 1, "WE#, CE# must be high during all address transitions" (p. 7). On the ACE,
  `/CE` is A15, so it stays low through every RAM-to-RAM address change, `$003B` to `$003C` included. `/WE` is high
  then.
  - Read cycle 1 on the same sheet shows the address changing with `CE#` low. So the note probably means "not writing"
    (`WE#` or `CE#` high), but the sheet doesn't say which.
  - Neither Hitachi sheet has the note. The B sheet asks only that the address be valid by the time `CS` falls (p. 8
    note 3). The plain sheet says the same under its read waveform (3) (book p. 274).
  - This is H3.

**F4. The sheets set no limit on how hard the outputs drive. On the ACE the Alliance drives about three times harder.**
- *The sheets:* all three give only VOH ≥ 2.4 V at −1 mA and VOL ≤ 0.4 V at 2–2.1 mA. They give no edge rate, AC drive,
  output impedance or limit on outputs switching together, and no VOH at the light loads a CMOS bus presents.
- *The record:* on the same bus and the same CPU-end probe, the Alliance's 1s go from 1 V to 3 V in a median 6.8–7.1 ns
  and the Hitachi's in 20.3 ns. The Alliance's overshoot to about 6.2–6.7 V at the probe; the long ground clips
  exaggerate the level. Into the same bus capacitance, a three-times faster edge draws about three times the current
  for each output that switches.
- *The record also:* every failing read is `$00`, then the page byte, so several outputs rise together. SCOPE.md result
  12 found that every failure that night needed that "seven lines rise, one stays low" transition.
- *So:* the sheets can't say whether the Alliance's switching current matters. This is H2.

**F5. The fall-back lies inside the sheet's undefined window, and the late reads end near the Alliance's tOE.**
- *The sheet:* undefined until tOE, 30 ns after `/OE` falls (Alliance).
- *The record:* the fall-back's final rise crosses 2.5 V at 38.9–42.7 ns. That is 29–33 ns after `/OE` if `/OE` falls at
  10 ns, and up to 40 ns after if it falls at 3 ns. The sheet measures tOE at 1.5 V into 50 pF; the ACE's line crosses
  2.5 V into a heavier, unmeasured load. So the good reads near a miss end at or just past the Alliance's tOE.
- *The comparison that can't be made:* the Hitachi's references show no fall-back, but neither do any Alliance
  references. The Hitachi has no windows before misses, so the record can't say whether it would fall back under the
  same conditions.
- *So:* a good read and a failing read take the same path until about 38 ns, then one recovers and the other doesn't
  (L4b). This is H1 and H8.

**F6. The Alliance's guaranteed low input level is 0.2 V narrower than the Hitachi's.**
- *The sheets:* Alliance VIL ≤ 0.6 V and VIH ≥ 2.4 V; Hitachi VIL ≤ 0.8 V and VIH ≥ 2.2 V (both Hitachi sheets). The
  Alliance allows −3.0 V for under 10 ns; the Hitachi allows −3.0 V for 50 ns.
- *The record:* on a line held at 0, the RAM's pin rises to 0.59–0.93 V as the other outputs switch (the good D5 reads in
  the miss windows). The ground clips exaggerate such levels, and the RAM's input pins were never probed.
- *So:* if an input held low coupled the same way, it would cross the Alliance's VIL but not the Hitachi's. A static
  RAM should still recover within tAA once the input settles, so a held wrong value would need more than this. This is
  H4.

**F7. The Alliance is a 3.3 V-centred part running near its 5.5 V maximum. Its sheet gives no VCC for its timing.**
- *The sheets:* the Alliance runs from 2.7 to 5.5 V, with typical values at 3.3 V (p. 4 note 5), and its AC table names
  no supply voltage. The Hitachi is a 5 V part: 4.5–5.5 V, with timing at 5 V ± 10%. The plain Hitachi sheet shows
  access time falling about 10% from 5.0 to 5.5 V (book p. 279). The Alliance publishes nothing on how its timing or
  drive moves with VCC.
- *The record:* 5.13–5.16 V in every leg. In BUILDUP.md's sweep (0CFR, with the cart), every level from 4.85 to 5.15 V
  failed, and 4.75 V wasn't seen to fail in four runs, which by A21 shows nothing either way.
- *So:* this is H6, with weak support.

**F8. The ACE loads the data lines more heavily than the Alliance's sheet tests.**
- *The sheets:* the Alliance is tested into 50 pF + 1 TTL; the Hitachi into 100 pF + 1 TTL (B -7/-8; plain, all
  grades). The plain Hitachi sheet shows access time rising about 30% from 100 to 500 pF (book p. 282).
- *The ACE:* D5 reaches 11 IC pins (U1, U2, U3, U4, U7, U8, U9, U15, U18, U21, U22) and 3 connector pins (J17, J18,
  J21), by `gatesim/nets-ace-rev1.0.txt`, plus a 10x probe in SCOPEROM. Its capacitance hasn't been measured. At
  5–10 pF a pin, plus the traces, it is likely above 50 pF; that is an estimate.
- *So:* the measured edges are into a load neither sheet tests. This is H7.

**F9. No sheet describes an internal mechanism that could hold a wrong value.**
- *The sheets:* none mentions address transition detection, an automatic power-down, an output latch, or a standby
  state entered while selected.
  - The B sheet's block diagram shows a "Timing Pulse Generator" (p. 4). Its retention note says "CS controls address
    buffer, WE buffer, OE buffer, and Din buffer" (p. 12 note 6; the plain sheet says the same, book p. 277).
  - The plain sheet's block diagram has no timing block. The Alliance's shows only a "control circuit".
  - The Alliance's currents (45 mA at the minimum cycle, 10 mA at a 1 µs cycle with CMOS levels) fit a part that draws
    current for each access, but say nothing about a latch.
- *The record:* the wrong value is held for about 210 ns with every input steady.
- *So:* a static RAM whose output followed its address through logic alone would settle to the stored byte within tAA
  of the last input change. Holding a wrong value for 210 ns needs one of two things: an input that stayed wrong that
  long, or something inside the chip that holds its value. The sheets describe neither. Test C2 checks for the second.

**F10. The sheets say nothing about single bits, and the bits follow the chip.**
- *The record:* the 2303 misses on D5 and D4, and the 2625 on D0 and D5. Each miss is one or two bits wrong, not a
  different byte. So each is a wrong bit, not a read of another address.
- *The sheets:* no per-bit figures. The Alliance's limits date from 2007, and its chips from 2023 and 2026.

**F11. The fault doesn't need `/OE` to fall at PHI2's rise. The record already shows it.**
- *The record:* SCOPE.md result 11 ran `romreads` at 2 MHz with the one-wire fix and the 74HCT00 (2303 in U7, 5.16 V).
  It failed 28 and 15 times. The decode put 17 and 9 of those on the pointer `$EF` read from RAM as `$FF` (D4, 0 to
  1).
- *The sheets:* with the one-wire fix, `/OE` is inverted `RWB`, so it stays low through both pointer reads. The read
  of `$003C` is then the sheets' read cycle 1. The output shows the old byte for tOH, is undefined until tAA, and holds
  the new byte until the next address change.
- *So:* a held wrong value is outside the sheet in that form of the read too. Whatever starts it doesn't need `/OE`'s
  falling edge. That result is one session with handled breaks, so it is a fail on record, not a measured shape. H5
  asks where in the cycle the wrong bit appears when `/OE` is held low.

## 5. Hypotheses and tests

Each hypothesis is an idea, not a finding. Each test is A/B/A, read as clean or fail before it runs, and counts are never
compared across a change (A21).

**What the rig can and can't see.**
- **Can:** RAMRIG's Mega reads the data 94 ns after PHI2 rises, after every event above (all before 45 ns). So it
  counts a held wrong value, a miss, exactly as the CPU would.
- **Can't:** it can't see a fall-back that recovers. That needs the scope on the RAM's pin, as in the rig's bench check.
- **Other differences:** the rig's address lands later (62.5 and 125 ns after PHI2 falls), still more than 300 ns before
  `/OE` falls. Its bus is lighter, which by H2 and H7 could make a clean T1 more likely.

| | Hypothesis | Test | Readings, fixed now | Where |
|---|---|---|---|---|
| H1 | The Alliance's output is updated more than once after it turns on, and a miss is a read whose last update leaves one bit wrong. The fall-back is the same event recovering (F2, F5) | (a) Look for the fall-back on the rig, CH3 on the RAM's pin, with nothing else on the data bus. (b) In fall-back reads, probe the RAM's `/OE` (pin 22), `/CE` (pin 20) and A0 (pin 10) against its own pin 14 with a short ground | (a) Seen: it arises in the RAM and its own inputs. Not seen: weak, since the rig's bus differs. (b) Any input crossing 1.5 V between 25 and 40 ns: the fall-back has an outside trigger. None: it starts inside the chip | Rig. On the ACE a probe on pin 22 changed the failure counts (SCOPE.md runs 7–9), so (b) belongs on the rig |
| H2 | The current drawn by the Alliance's own fast output edges, several rising together, disturbs a bit (F4) | After T1 fails, one change at a time: (a) 100 Ω in series with each RAM data pin, at the RAM; first check on the scope that it slows the edges toward the Hitachi's. (b) `$3B` holds `$FF`, so the bus starts high and the page byte's 1s don't switch. The rig replays the same addresses; a 6502 couldn't. (c) 1 µF ceramic directly across pins 28 and 14, beside the 100 nF | For each: the change leg clean, with the as-built legs either side failing, means the change stops it on the rig. A fail means it doesn't | Rig. (c) can also run on the ACE without moving a probe. The ACE already has C16, 100 nF, with a pad 3.9 mm from U7's supply pins (Rev 1.0 PCB) |
| H3 | The address changing while `/CE` is low matters (F3, the Alliance's write note 1) | The rig holds A15 (`/CE`) high from PHI2's fall until the address has settled, then low before PHI2 rises, so every address change happens with `/CE` high. `/CE` then falls about 300 ns before the data is needed, against a tACE of 55 ns | Clean with fails either side: the fault needs `/CE` low across the address change. Fail: it doesn't | Rig only. On the ACE it would need new gating |
| H4 | An input held low rises past the Alliance's 0.6 V while the outputs switch (F6) | Measure as in H1 (b), on every input that is low during the `$3C` read: A0–A14, `/CE`, `/OE`. If one crosses 0.6 V, damp that line (series resistor) and run A/B/A | Damped leg clean with fails either side: that line's noise is needed. No input crosses 0.6 V: H4 is dropped | Rig |
| H5 | The wrong bit is set off by the RAM's own outputs switching from `$00` to the page byte, not by anything tied to PHI2's rise (F4, F11) | `/OE` from inverted `RWB` (the one-wire fix), so `/OE` stays low and the outputs switch about tAA after the address change, about 200 ns before PHI2 rises. Capture a miss with the scope on the failing bit | The wrong level first appears within about 60 ns of the address change: it follows the output switching. It first appears near PHI2's rise: it follows something on PHI2's edge. F11 already shows that this setup fails | Rig (RAMRIG's *Later* item); or a SCOPEROM leg on the ACE with the one-wire fix and the window moved earlier |
| H6 | The Alliance's behaviour at 5.16 V, near its 5.5 V maximum, matters (F7) | A rig run at 4.6 V against 5.16 V. The ATmega2560 needs 4.5 V at 16 MHz | Clean at 4.6 V with fails either side: VCC matters on the rig. Fail: it doesn't need 5.16 V | Rig |
| H7 | The ACE's heavier data-line load matters (F8) | First measure D5 to ground on the unpowered ACE, with U7 out, using an LCR meter at 1 MHz. If T1 is clean, add that capacitance to each rig data line (RAMRIG's *If T1 is clean*) | Fails with the load added and is clean without: the load is needed on the rig | ACE (the measurement), then the rig |
| H8 | The fall-back depends on the page value, not on when the capture was taken (F5: it shows only near misses, which come on other pages than the references' `$FE`) | Rig firmware that strobes a reference on chosen pages, such as the 2625's odd pages `$E1`–`$FD`, captured on a schedule, not on a miss | Fall-backs on those pages at scheduled times: they follow the page. None: they follow the moments near a miss, and that needs its own test before any claim | Rig with the scope |

**Measurements that place the sheets' numbers.** These aren't cause tests.
- **C1. `/OE`'s fall after PHI2's rise on the ACE,** at U14 pin 8, in a leg with no misses needed. Every tOE comparison
  above assumes about 10 ns. A probe's effect on the fault doesn't matter for a timing measurement.
- **C2. Each chip's supply current on the rig,** a DMM in series with pin 28. Measure with `/CE` low, `/OE` high and the
  address still, then with A0 toggling at 1 MHz.
  - Reading: if the current with the address still is near the chip's standby figure and rises with toggling, the chip
    does its work on address changes and idles in between. That is something none of the sheets describes (F9).
  - Run it on the Alliance and on the Hitachi.
- **C3. The Hitachi's address access time on the rig:** `/CE` and `/OE` low, A0 toggled, data timed at 1.5 V.
  - Reading: under 70 ns fits the -70 marking and the B sheet's -7 column; 70–85 ns fits the plain sheet's -8 column
    better. It settles how far each sheet speaks for this chip.

## 6. What the sheets don't say

- **The Alliance's AC limits name no supply voltage.** They may hold anywhere from 2.7 to 5.5 V, or only near 3.3 V;
  the sheet doesn't say.
- **How hard the outputs drive.** There is no edge rate, AC drive or output impedance, no limit on outputs switching
  together, and no requirement for decoupling. The only output figures are DC ones at 1–2 mA.
- **A high level for a CMOS reader.** VOH is given only at −1 mA, as 2.4 V, below the W65C02S's 3.61 V.
- **Input transition times and ringing.** There is no maximum rise or fall time for the inputs. Over- and undershoot are
  given only as a level and a duration, and the Alliance's are "characterized, not 100% tested" (p. 4 note 3).
- **What the output shows between turn-on and tOE.** It is undefined in all three sheets.
- **Any internal timing:** address transition detection, an automatic power-down, an output latch, or a selected
  standby state. The only hint is the B sheet's unexplained "Timing Pulse Generator".
- **Whether an output, once valid, may change while every input is steady.** The waveforms imply it may not ("Data
  Valid" until tOH or tOHZ), but no sheet says it in words.
- **A minimum output-off time** for the Alliance (the Hitachi gives 0), so no sheet carries the CPU's 10 ns read hold.
- **Anything per bit,** or any sign of which die is inside a given date code.
- **Power-up.** There is no supply ramp rate and no state at power-on. The Alliance's retention waveform asks for
  `CE#` ≥ VCC − 0.2 V through retention, and a recovery time of tRC afterwards (p. 8).
- **An exact sheet for the Hitachi chip.** No sheet names HM62256LP-70, and a 2004 date code (if 0432 is one) is later
  than both.

**Errata and inconsistencies noticed:**
- The B sheet gives its data-retention recovery time tR as "tRC" in the unit column "ms" (p. 12). The plain sheet gives
  "ns" (book p. 277).
- The Alliance quotes typical currents at 3.0 V on its features page (p. 2), but defines its typical values at 3.3 V
  (p. 4 note 5).
- The Alliance's write note 1, "WE#, CE# must be high during all address transitions", conflicts with its own read
  cycle 1 if it is read literally (F3).

## Method and sources

- **The datasheets:** `~/Downloads/AS6C62256-23-March-2016-rev1.2.pdf`, `~/Downloads/hm62256b.pdf` and
  `~/Downloads/82472.pdf`, read page by page.
- **The other sheets:**
  - the W65C02S (WDC, 8 April 2022) and the SN74HC00 (TI SCLS181H) from `logs/reviews/ratings-2026-11-26/txt/`;
  - the SN74HCT00 (TI SCLS062F) from `gatesim/ds/`.
- **The record:**
  - SCOPEROM.md, RAMRIG.md and BUILDUP.md (A24's sweep);
  - `scope/SCOPE.md` (results 12 and 13, runs 7–11 and the evaluation);
  - GATESIM.md and `gatesim/ds/SOURCES.txt`;
  - the bench notes of L1, L2, L4, L4b, L6 and L8.
- **The netlist and PCB:**
  - D5's loads from `gatesim/nets-ace-rev1.0.txt`;
  - U7's nearest capacitor from the Rev 1.0 PCB (`AC6502-ACE/Hardware/ACE Board/Rev 1.0/ACE Board.kicad_pcb`): C16,
    100 nF, VCC to GND.
- **The measured timing:**
  - Recomputed from every capture's JSON in `logs/scoperom-2026-11-27/L1`, `L2`, `L4`, `L4b`, `L6` and `L8`. The
    decoding is `watch.py`'s `volts()` and `crossings()`.
  - Each cycle's driven level is taken 30–10 ns before PHI2's fall, as `bit_at()` does.
  - Crossings are interpolated between 4 ns samples.
  - The scripts were throwaway work in the session's scratchpad and weren't kept; the method above rebuilds them.
- **The probes:** the scope's 10x probes with 15 cm ground clips. Crossing times and comparisons within one capture or
  one probe setup are trusted. Levels during the ringing after an edge are not (SCOPE.md, *Equipment*).
