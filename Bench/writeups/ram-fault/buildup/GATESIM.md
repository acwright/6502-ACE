> **Archived 2026-11-28.** Never built, and not a bench session, so nothing here moved to the repo. The investigation's findings are in AC6502-ACE `Bench/ALLIANCE-RAM.md`.
# GATESIM: a steppable, gate-by-gate timing page for the ACE's read fault

**Status: a plan for the owner to rule on, 2026-11-26.** Nothing in it has been built. It touches nothing on the
bench, in `buildup/checker/`, in `bu.mjs`, in BUILDUP.md, STEPS.md or RAMSOAK.md, or in the KiCad repos. Its working
files are in `buildup/gatesim/` (listed at the end).

## Why, and what the page can't do

The owner asked for a gate-by-gate simulation of the reads around the fault, as an interactive HTML page with a
scope-style timing diagram that can be stepped and slowed to human speed. Its delays come from datasheets, set by
default to the fastest each part may run, because the owner wants to see what fast parts do. Its purpose is
understanding.

It can't rule a cause in or out:
- It computes when each gate and memory would switch if every part ran at the figures chosen. No real part is
  bound to those figures, and the fastest figures are mostly assumptions (*Which delay figures*, below).
- It is digital. Ringing, ground bounce, coupling, thresholds that move, and a line drifting while nobody drives it
  are all outside it. The RAM Read Hold doc's evaluation says a 0 read as 1 needs exactly something of that kind:
  "another driver, coupling, ground bounce, or the RAM chip itself as its outputs switch off."
- So the page will not show the fault itself. In every modelled cycle, every driver of the data bus is gated by
  PHI2 (U7 and U8 by `RB`, the cart's flash by `OEB`), so no modelled part drives the bus during the CPU's hold
  window except the part being read. This is a property of the model, worked out below. It says nothing about the
  real board.
- Any idea the page suggests is a hypothesis. It gets its own bench test, A/B/A, with its readings fixed before that
  test runs (BUILDUP.md A21: a clean run means only that the fault didn't show in that run).
- The page states timing facts of the model ("U7 stops driving at 1502.70 ns"). Its text never calls anything a
  cause or an explanation. The proof checks the wording (P8).

## The machine modelled, as built

The owner's ACE Board Rev 1.0 (`REVISIONS.md`: the Rev 1.0 files are as made, and its PCB matches JLCPCB's order
Y91), in its build-up state:
- **U7** is the Alliance AS6C62256 (2303). **Its `/OE` (pin 22) is on `RB`**, as the Rev 1.0 netlist draws it. The
  one-wire fix (Rev 1.1's `/OE` from inverted `RWB`, the build notes' change 10) is **not fitted**: pin 22 was
  straightened and put back in its socket before step −1 (BUILDUP.md *Fixed for every step*; STEPS.md *Before step
  −1*). `/CE` (pin 20) is `A15`; `/WE` (pin 27) is `WB`.
- **U14** is the TI 74HC00 `54AG5VM G4`, the same in every step (BUILDUP.md *Fixed for every step*, decided
  2026-11-24). A 74HCT00 fits the same socket; the page offers it as a choice.
- **The RAM Patch 1.1** sits in U12 and U13's places. It changes none of `RB`, `WB`, `PHI2`, `RWB`, U7's `/CE` or
  `/OE`. Its netlist's nets are only `A8`, `A9`, `B18`, `BANK_SEL`, `IO1`, `IO1B`, `IO2B`, `LOADH`, `LOADL`,
  `U17_PIN8`, `WB`, `VCC` and `GND` (`gatesim/nets-rampatch-rev1.1.txt`): it reads `WB` and drives only the bank
  latches' enables and `B18`, which go to U15, U21 and U22, out of the machines modelled (REVISIONS.md, ACE RAM
  Patch Rev 1.1; BUILDUP.md *The base*).
- Every modelled pin was checked against the Rev 1.0 schematic netlist (`logs/reviews/rtc-2026-11-26/nets.json`) and
  against the Rev 1.0 PCB's own pad nets, which outrank the schematic. They agree
  (`gatesim/pcb-pads-rev1.0.txt`).

Two machines from the record:
- **0CFR** (default): the base, the Alliance, the 1 MB Flash Cart in J17, the CF adapter and card, and U18. It
  failed in all 10 of its runs on the brick, and in at least one run at every level of the sweep (STEPS.md). The
  cart grounds `HRDB` (its J1 `EXP0` and
  `EXP1` are on GND), so the cart answers `$C000`–`$FFFF`.
- **0X**: the base and the Alliance, no cart. `HRDB` is held high by R25, so U8 answers `$C000`–`$FFFF`. It failed
  once in four runs (A20).

## The cycles

### How the CPU sequences `lda (zp),y` and `lda (zp)`

The W65C02S datasheet (WDC, 8 Apr 2022) gives the counts but no cycle-by-cycle table: `(zp),y` takes 5 cycles, one
more when the page is crossed, and `(zp)` takes 5 (Table 4-1, p20). On the W65C02S the extra cycle re-reads the last
instruction byte (Table 7-1, p30). The order of the reads is in the W65C816S datasheet (WDC, 13 Mar 2024), Table 5-7,
p39, modes 12 `(d)` and 13 `(d),y`, whose notes say notes 4–7, 9 and 10 apply to the W65C02S too (p43):

| Cycle | Address | Read |
|---|---|---|
| 1 | PC | opcode |
| 2 | PC+1 | the zero-page operand |
| 3 | zp | pointer low byte (AAL) |
| 4 | zp+1 | pointer high byte (AAH) |
| 4a | only when AAL + Y carries (note 4) | the extra cycle |
| 5 | AAH:AAL + Y | the data |

ROMREADS' pointer low byte is `$00`, so AAL + Y never carries and there is no cycle 4a. **The read of `$3C` is
exactly one cycle before the cart or ROM read**, never two. The page byte the records show is the byte the CPU
latched at the end of cycle 4.

### The two cases (`gatesim/cycles.txt` has every address line that changes)

The time axis starts at the PHI2 fall that begins c2. At 2 MHz each cycle is 500 ns: PHI2 low for 250 ns, then high
for 250 ns. The CPU latches each read as PHI2 falls at the end of its cycle. Addresses come from the frozen listing
(`checker/build/checker-A.lst`, which loads at `$0800`), data from the pinned images, read only.

**Case A, ROMREADS,** `lda ($3B),y` at `$09B3` (listing lines 421–430), page `$DB`, Y = `$00`:

| Cycle | Time (ns) | Address | Driver | Byte | What it is |
|---|---|---|---|---|---|
| c2 | 0–500 | `$09B4` | U7 | `$3B` | the operand |
| c3 | 500–1000 | `$003B` | U7 | `$00` | the pointer's low byte, "the byte before" in every ROMREADS record |
| c4 | 1000–1500 | `$003C` | U7 | `$DB` | the pointer's high byte: the read recorded as `$DB` read as `$FB` |
| c5 | 1500–2000 | `$DB00` | cart U1 (0CFR) / U8 (0X) | `$09` / `$84` | bank 0's byte (`CartReads-1M.crt`), or BIOS 2.2.0's |
| c6 | 2000–2500 | `$09B5` | U7 | `$D1` | the next opcode, `cmp ($3B),y` |

Had c4 latched `$FB`, c5 would read `$FB00`: `$FB` on the cart (bank 63's unused pages hold their page number) or
`$00` from BIOS 2.2.0. The page says this in one line under the cycle header; it doesn't simulate it.

**Case B, RAM then RAM: the RMW read-back,** `lda ($F8)` at `$0D35` (listing lines 809–811), cell `$72` holding `$DB`,
as in 0CFRNC run B ("ROR `$72` read back `$DB` as `$FB`"):

| Cycle | Time (ns) | Address | Driver | Byte | What it is |
|---|---|---|---|---|---|
| c2 | 0–500 | `$0D36` | U7 | `$F8` | the operand |
| c3 | 500–1000 | `$00F8` | U7 | `$72` | pointer low byte |
| c4 | 1000–1500 | `$00F9` | U7 | `$00` | pointer high byte: the `$00` on the bus before |
| c5 | 1500–2000 | `$0072` | U7 | `$DB` | the cell: the read that failed in the RMW records |
| c6 | 2000–2500 | `$0D37` | U7 | `$85` | the next opcode, from RAM: U7 stays selected throughout |

The page lets the owner pick the ROMREADS page (`$DB`, `$D7`, `$CF`, `$EB`, `$FD`, the pages in the records) and Y.
No other code is modelled; this is not an emulation.

## The lines

### Included

| Line | Designator.pin | Net | Why |
|---|---|---|---|
| PHI2 at the CPU | U1.37 | `PHI2` | the time reference; the CPU latches each read as it falls (W65C02S Figure 6-3, p26) |
| PHI2 at U14 | U14.10, U14.12 | `PHI2` | `RB`'s and `WB`'s clock input; drawn apart only if its skew isn't 0 |
| PHI2 at the cart | J17.17 → cart U4.6 (E3) | `PHI2` | the cart's `/OE` gate, 0CFR only; drawn apart only with skew |
| RWB | U1.34 → U14.4, .5, .9; J17.13 → cart U4.1 | `RWB` | `RB`, `WB` and `OEB` all use it; it stays 1 in every modelled cycle |
| A15 | U1.25 → U7.20, U11.9, U16.12, J17.8 → cart U4.3 | `A15` | the RAM's `/CE`; both decodes |
| A14 | U1.24 → U7.1, U8.1, U11.2, U16.1/.2, J17.10 → cart U4.2 | `A14` | both decodes |
| A13 | U1.23 → U7.26, U8.26, U16.5, J17.12 → cart U5.13, U6, U7 | `A13` | the ROM decode, the cart's bank gates |
| A0–A12 | U1.9–.20, .22 → U7, U8, J17 → cart U1 | `A0`–`A12` | one bus row: the memories' output hold and access after an address change |
| HRDB | J17.4/.6, R25 → U11.1 | `HRDB` | static: low with the cart, high without; picks the cart or U8 |
| inverted RWB | U14.6 → U14.13 | `Net-(U14-Pad13)` | `WB`'s other input |
| RB | U14.8 → U7.22, U8.22 (and U18.22, J21.8 on 0CFR) | `RB` | the RAM's and ROM's `/OE`: their release as PHI2 falls |
| WB | U14.11 → U7.27 | `WB` | the RAM's `/WE`, high in every read; one of U7's three controls |
| U8's select | U16A–D, U11A–D → U14A (U14.1/.2 → .3) | the `Net-(U16-…)`, `Net-(U11-…)` nets, `REB` → U8.20 | U8's `/CE` on 0X; on 0CFR it stays high, drawn so any glitch shows |
| OEB | cart U4.7 → cart U1.32 (and U2.32) | `OEB` | the flash's `/OE`: low only while PHI2 is high with A15, A14 and RWB all 1 |
| FA13–FA18 | cart U6.3/.6/.8/.11, U7.3/.6 → cart U1 | `FA13`–`FA18` | one bus row: the flash's bank address (bank 0 below `$E000`, all ones above) |
| CE1B | cart U8.4 → cart U1.30 | `CE1B` | static low: bank bit B6 is 0 in every checker run (A8), so U5B holds `CE2B` high |
| Data bus | U1.26–.33 ↔ U7.11–.19, U8.11–.19, J17 → cart U1.21–.29 | `D0`–`D7` | one row: the value, who drives it, held or two drivers |
| D5, D4, D0 | U1.28, U1.29, U1.33 | `D5`, `D4`, `D0` | traces of the bits in the records (decision 10) |
| U7, U8, cart U1 | — | — | a row each: off, turning on, driving, holding old data |
| CPU latch | U1 | — | tDSR before and tDHR after each read's PHI2 fall |

### Left out, and why

| Left out | Why |
|---|---|
| X1, U5 (74HC163), J1 | They set PHI2's period and duty only: U5 Q2 (pin 12) through J1 pins 3–2. PHI2 at U1.37 is the reference, so their delays shift every edge alike. Measured: 2.000 MHz, 50% duty (`scope/SCOPE.md` result 1) |
| U19 (74HC138) and SW69 | Its IO selects aren't qualified by PHI2, but the parts they select on 0CFR (U18 on `IO3B`, the CF card on `IO4B`) have their `/OE` on `RB`, and no modelled cycle addresses `$8000`–`$9FFF` |
| U17 and the RAM Patch 1.1 | Bank-latch decode only; nothing reaches U7, U8, `RB` or the cart |
| U4 (ACIA), U10, Y1 | U4 is selected only by `IO5B` (`$9000`); never addressed here |
| U18 (RTC), the CF adapter and card (0CFR) | Loads on `RB` and the data bus; never addressed here. Their loads are covered only by the delay modes |
| Cart U2 (the second flash) | Deselected (`CE2B` high); a load only |
| Cart U3 (bank latch), cart U5A | Static during reads (`BANKCLK` and `WEB` pulse only on writes to `$C000`–`$FFFF`) |
| U2, U3, U6, U9, U15, U20, U21, U22 | Not fitted on 0X or 0CFR |
| SYNC, RDY, BE, IRQB, NMIB, RESB, SOB | Static in these cycles (interrupts off; RDY and BE pulled up). Opcode fetches are marked in the cycle header instead of a SYNC trace |
| D1, D2, D3, D6, D7 as traces | Same drivers and the same timing as D5, D4 and D0 in this model; shown in the bus row, and any can be switched on |
| A0–A12 as traces | No gate between them and the memories in the modelled paths; one bus row carries them |
| Analog behaviour | Outside a digital model (*Why*, above) |

## The gates and their delays

All figures are at 25 °C with a 50 pF load unless noted. The full table, with every column and note, is
`gatesim/delays.csv`; the page carries the same table. "Fast", "typ" and "slow" at 5.15 V follow the rules in the
next section: **[D]** datasheet, **[M]** measured, **[R]** the fastest rule, **[A]** assumption.

### The glue

| Part (path) | Datasheet, page | Published at 4.5 V / 6 V | Min | Fast @5.15 V | Typ | Slow |
|---|---|---|---|---|---|---|
| U14C 74HC00, U14.10 PHI2 → U14.8 `RB` | TI SN74HC00 SCLS181H §6.7, p6 | typ 9 / 8; max 18 / 15; −40–85 °C max 23 / 20 | none | **2.70 [M]** falling PHI2; 4.28 [R] rising | 8.57 | 16.70 |
| U14A, U14B, U14D, U11A–D, U16A–D (74HC00) | same | same | none | 4.28 [R] | 8.57 | 16.70 |
| U14 as a 74HCT00 (the choice) | TI SN74HCT00 SCLS062F §5.5, p5 | at 4.5 V / 5.5 V: typ 11 / 10; max 20 / 18; −40–85 °C 25 / 22 | none | 6.86 [M] at U14C; 5.17 [R] | 10.35 | 18.70 |
| Cart U4 74HC138, E3 (PHI2) → /Y7 `OEB` | Nexperia 74HC_HCT138 Rev 10 Table 7, p7 | typ 17 / 14; max 20 (as printed) / 26; −40–85 °C 38 / 33 | none | 7.85 [R] | 15.70 | 22.60 (see below) |
| Cart U4, An (RWB, A14, A15) → /Y7 | same | typ 15 / 12; max 30 / 26 | none | 6.85 [R] | 13.70 | 28.27 |
| Cart U6, U7 74HC32, A13 + Bn → FAn | Nexperia 74HC_HCT32 Rev 10 Table 7, p6 | typ 8 / 6; max 18 / 15 | none | 3.57 [R] | 7.13 | 16.70 |
| Cart U5B 74HC139 → `CE2B` (static) | Nexperia 74HC_HCT139 Rev 6 Table 7, p6 | typ 14 / 11; max 29 / 25 | none | 6.35 [R] | 12.70 | 27.27 |
| Cart U8 74HC1G04 → `CE1B` (static) | Nexperia 74HC_HCT1G04 Rev 7 Table 8, p5 | typ 9 / 8; −40–85 °C max 21 / 18 only | none | 4.28 [R] | 8.57 | 19.70 (85 °C) |

- **U14C, measured** (`scope/SCOPE.md`, the only gate measured on this board): `54AG5VM G4`, PHI2 at U2 pin 25 to
  `RB` at U7 pin 22, 5.06–5.14 ns at 2.5 V and 2.72–2.81 ns at 1.4 V (results 4 and 13, VCC 5.12–5.16 V). Also
  `63ANVHK E4`, 7.81–7.88 / 4.89–5.04 ns (results 5 and 13), and the 74HCT00 `18ANHYM G4`, 9.74 / 6.86 ns
  (result 6). Only `RB` rising (PHI2 falling) was measured. PHI2 was taken at U2 pin 25; at U14's own pin 10 the
  same delay read 1.7 ns longer (results 2 and 3), and the CPU's pin 37 was never probed. In 2026-11-23's setup,
  pin 22 was bent out and fed by a jumper; it is now back on the track.
- **The cart's E3 → /Y7 at 4.5 V, 25 °C** is printed as 20 ns max, in the PDF's own text layer as well as the
  extract. That is less than its own 26 ns at 6 V and the 30 ns from the address inputs, so it looks like a misprint.
  The table and the worked example use the printed figure (22.60 ns at 5.15 V). Decision 5 recommends 30 ns at
  4.5 V until Nexperia's figure is confirmed, which makes it 28.27 ns.
- The lots of U11 and U16 aren't recorded; BOM.md Rev 1.0 names TI SN74HC00N.

### The CPU (W65C02S, Table 6-3, p25, the 5.0 V ±5% column, which applies at every speed at 5 V)

| Figure | Published | Meaning here | Fast | Typ | Slow |
|---|---|---|---|---|---|
| tAH, address and RWB hold | 10 min | the address can't change before 10 ns after PHI2 falls | change at 10 | 20 [A] | — |
| tADS, address setup | 30 max | the new address is out by 30 ns | — | — | change at 30 |
| tDSR, read data setup | 10 min | the CPU's requirement | 10 | 10 | 10 |
| tDHR, read data hold | 10 min | the CPU's requirement | 10 | 10 | 10 |
| tPWH, tPWL; tR, tF | 35 min; 5 max | met: 250 ns each at 2 MHz; PHI2's fall measured under 6 ns | ideal edges | | |

tDSR and tDHR are what the CPU needs, not delays, so no mode changes them; the page draws the 20 ns window around
each read's PHI2 fall. Measurement points are 50% VDD (Figure 6-3 note 1, p26). The data inputs switch somewhere
between 0.3 and 0.7 VDD (Table 6-2, p24).

### The memories

| Part | Datasheet, page | Release (/OE or /CE high → off) | Output hold after an address change | Turn-on (low-Z) | Access |
|---|---|---|---|---|---|
| U7 AS6C62256-55 | Alliance rev 1.2 (23 Mar 2016), AC table PDF p5 ("Page 4 of 12"); notes PDF p6 | tOHZ ≤ 20, tCHZ ≤ 20, no min | tOH ≥ 10 | tOLZ ≥ 5, tCLZ ≥ 10 | tOE ≤ 30, tAA, tACE ≤ 55 |
| U7 as the Hitachi (the choice) | HM62256B Rev 6.0 (1997), −7 column, p7 | tOHZ, tCHZ 0–25 | tOH ≥ 5 | tOLZ ≥ 5, tCLZ ≥ 10 | tOE ≤ 40, tAA ≤ 70 |
| U8 AT28C256-15 | Microchip DS20006386B Table 6-2, p11 | tDF 0–50 | tOH ≥ 0 | not published | tOE 0–70, tCE, tACC ≤ 150 |
| Cart U1 SST39SF040-70 | Microchip DS20005022F Table 7-1, p11 (VDD 4.5–5.5 V) | TOHZ, TCHZ ≤ 25, no min | TOH ≥ 0 | TOLZ, TCLZ ≥ 0 | TOE ≤ 35, TAA, TCE ≤ 70 |

- The AS6C62256's off and on times are "guaranteed by device characterization, not production tested", measured
  ±500 mV from steady state into 5 pF, and "at any given temperature and voltage condition, tOHZ is less than tOLZ"
  (notes 4 and 5, PDF p6). Its AC reference level is 1.5 V (PDF p4). Its one table covers 2.7–5.5 V.
- The SST39SF040's on and off times are "measured only for initial qualification" (Table 7-1 note 1).
- The owner's Hitachi is marked HM62256LP-70. No sheet of that exact name was found; the 1993 Hitachi SRAM data book
  lists HM62256LP-8 to -15 only, so the page uses the HM62256B-7 column and says so.

## Which delay figures: the fastest by default

### The owner's choice and the races

"Upper limit (fastest)" and "assume the worst" first looked like they pulled apart: a datasheet's maximum is the
slowest a part may be. The owner has since said they mean the fastest the parts can run, because they think fast
parts are the likely reason. **That is the page's default setting, not an established cause.**

For the race the fault sits at, the two agree. Each race has its own worst case:

| Race | Must finish first | Races it | Its worst case | Mode that shows it |
|---|---|---|---|---|
| R1. Read hold at the end of a read | the part being read keeps driving to tDHR (10 ns) after PHI2 falls | its release: U14C + tOHZ, A15 + tCHZ, the address + tOH; for the cart, U4 + TOHZ | everything that ends a drive comes early | **Fastest** |
| R2. Overlap at the next cycle | the last driver lets go | the next driver turns on after PHI2 rises | turn-off late, turn-on early | **Overlap** |
| R3. Read setup | the byte is valid 10 ns before PHI2 falls | the access paths | everything late | **Slowest** |

So the fastest view is the worst case for R1. Overlap and Slowest stay on the switch for R2 and R3 (decision 6).

### What "fastest" means where no minimum is published

No 74HC datasheet here publishes a minimum delay, and most memory off-times have only a maximum. The proposed rules
(decisions 1 and 3), each labelled on the page:

| Kind of figure | Published | Which way it runs | Fastest (default) | Typical where none is published | Slowest |
|---|---|---|---|---|---|
| 74HC/HCT propagation delay | typ and max | how soon the output follows | **half the typical** at the chosen VCC [R] | the typical [D] | the 25 °C max [D] |
| U14C, PHI2 falling → `RB` rising | measured | — | **2.70 ns [M]** | the typical | the 25 °C max |
| Release: tOHZ, tCHZ, TOHZ, TCHZ, tDF | max only, or 0–max | the latest it lets go | **0 ns** [A] (the Hitachi and the AT28C256 publish 0) | midpoint [A] | max |
| Output hold after an address change: tOH, TOH | min only | the soonest the old byte may go | **the min** [D] | midpoint [A] | the access time max [A] (the old byte held until the new is valid) |
| Turn-on: tOLZ, tCLZ, TOLZ, TCLZ | min only | the soonest the output drives | **the min** [D] | midpoint [A] | the access time max [A] (driving by the time it's valid) |
| Access: tOE, tAA, tACE, TOE, TAA, TCE, tACC | max only (AT28C256 tOE 0–70) | the latest the byte is valid | **the turn-on or hold time** [A] (valid as soon as it drives) | midpoint [A] | max |
| CPU address and RWB change | tAH min 10, tADS max 30 | when the lines move | at 10 ns | at 20 ns [A] | at 30 ns |
| tDSR, tDHR | min 10 | the CPU's requirement | 10 | 10 | 10 |

Why half the typical for a gate: the only gate measured on this board, U14's `54AG5VM G4`, ran PHI2 to `RB` in
5.06–5.14 ns at 2.5 V. That is 0.6 of the SN74HC00's typical at that supply (8.57 ns). Half the typical (4.28 ns) sits
just under it, so no modelled gate is slower than a real one has been. Every gate keeps a delay, so the page still
shows the order in which the gates switch, which is what it is for. The other choices are in decision 1.

Why the measured 2.70 ns for U14C: it is the fastest figure on record for the most important gate, and it is taken
at 1.4 V. The AS6C62256 specifies its times from 1.5 V (PDF p4), so the RAM sees `/OE` rise when `RB` crosses about
1.5 V, not at the 74HC00's 50% point. On a rising edge that is about 2.3 ns sooner (5.14 against 2.81 ns, SCOPE.md
result 13). Its caveats are listed under the glue table.

### The four modes on the switch

- **Fastest** (default): the table's fast column. The worst case for R1.
- **Typical**: the published typicals; midpoints where none is published.
- **Slowest**: the 25 °C maxima. The worst case for R3.
- **Overlap**: anything that starts a drive, a new address or a select comes as early as allowed; anything that ends
  a drive or ends an old byte comes as late as allowed. The worst case for R2.

Every row can also be edited by hand, in any mode, so a measured figure can be tried later.

## VCC

- The 74HC delays are published at 2, 4.5 and 6 V (the 74HCT00 at 4.5 and 5.5 V). The bench has run from 4.75 to
  5.19 V at TP1–TP2. **Recommended (decision 7): a VCC selector that interpolates each 74HC/HCT figure linearly
  between its 4.5 V and 6 V (or 5.5 V) columns**, offering 4.5, 4.75, 4.85, 4.95, 5.05, 5.15, 5.19 and 6.0 V, default
  5.15 V. The interpolation is labelled as an assumption.
- **Only the glue moves with VCC.** The AS6C62256 has one table for 2.7–5.5 V, the W65C02S one column for
  5.0 V ±5%, the SST39SF040 and the AT28C256 one each for 4.5–5.5 V. The measured U14 figures were taken at
  5.12–5.16 V and don't move.
- So in this model, the sweep's range (4.85 to 5.15 V) moves the 74HC00's fast delay by about 0.1 ns and its
  maximum by about 0.6 ns. The page shows this as it is; it says nothing about how the real parts move.
- **The clock** (decision 12): 2 MHz by default, and 1 MHz (U5 Q3 through J1 pins 1–2). At 1 MHz the phases are
  500 ns, and nothing within 250 ns of a PHI2 edge moves. The record's open question "why the clock matters" (the
  doc's *Still open*) is one the model can't answer, and the page says so.

## The bus model

Kept small, and every assumption is listed on the page.

**A driver's output** (U7, U8, cart U1; the CPU drives the bus only on writes, and none is modelled) is in one of
four states, per bit:
- **off**: `/CE` or `/OE` high (or `/WE` low), once its release time has passed;
- **turning on**: enabled and past its turn-on time, but before its access time: driving, value not yet valid;
- **driving**: the byte of the address it last settled on;
- **changing**: still enabled after the address moved, past tOH and before the new access time: driving, value
  not valid.

**The bus line resolves:**
- **one driver**: its value, drawn solid;
- **nobody**: the last driven value, drawn dotted over a grey band marked "held, no driver". The model keeps it for
  as long as the sequence lasts (capacitance, no leakage, no coupling). The model can't change a held line, so it
  can't show anything that pushes one;
- **two or more**: if they all drive the same valid value, that value marked "two drivers agree"; otherwise red,
  "two drivers".

**Each read's latch**, at its PHI2 fall at U1.37, gets one of three readings:
- **guaranteed**: one driver holds a valid value from tDSR before to tDHR after;
- **held by charge only**: the value is right and steady, but nobody drives some of the window. No datasheet
  promises such a read;
- **undefined**: the value changes, goes invalid, or meets a second driver inside the window. The page doesn't say
  what the CPU would read.

**Assumptions** (listed on the page, numbered):
1. Digital levels only. Each edge is an instant at its datasheet's reference level: 50% VCC for the logic and the
   CPU, 1.5 V for the memories. Thresholds don't move with VCC.
2. One delay per gate, the same for rising and falling outputs (the datasheets give one tpd). Transport delay: every
   input change schedules an output change, so short glitches are drawn.
3. All CPU outputs change at the same instant in each mode, somewhere between tAH and tADS; the page shades that
   window on the address rows. No skew between lines.
4. A line nobody drives keeps its level.
5. Each memory switches all eight bits together, and follows its datasheet at any VCC.
6. PHI2 is ideal with a 50% duty, the same at every pin unless the skew fields say otherwise (decision 8).
7. Static: `HRDB`; B0–B6 (bank 0 in the `$C000` window, bank 63 at `$E000`, as every run's M line checked, A8);
   RDY, BE, IRQB, NMIB, RESB, SOB.
8. Loads, trace lengths, temperature and lot are covered only by the modes.
9. The fast figures where none is published are the plan's rules, not data.

## A worked example, at the default settings

Fastest, 5.15 V, 0CFR, Case A, U14C at 2.70 ns, skew 0. These figures come from the delay table alone, worked by hand.
The proof (P3) checks the page against figures like these.

| t (ns) | Event | From |
|---|---|---|
| 1000.00 | PHI2 falls: c3's latch of `$00` | |
| 1002.70 | `RB` rises; U7 stops driving at once (tOHZ 0) | U14C 2.70 [M]; [A] |
| 1010.00 | address `$003B` → `$003C`; A15 stays 0, U7 stays selected | tAH [D] |
| | c3's latch: `$00`, driven to 1002.70, then **held by charge only** for 7.30 ns of the 10 | |
| 1254.28 | `RB` falls (PHI2 rose at 1250.00) | U14C 4.28 [R] |
| 1259.28 | U7 drives `$DB`, valid at once | tOLZ 5 [D]; tOE = tOLZ [A] |
| 1500.00 | PHI2 falls: c4's latch of `$DB` | |
| 1502.70 | `RB` rises; U7 stops driving | U14C [M]; [A] |
| 1510.00 | address `$003C` → `$DB00`: A15, A14 rise; U7's `/CE` rises (already off); `REB` stays high; cart U4 stays disabled (PHI2 low) | tAH [D] |
| | c4's latch: `$DB`, driven to 1502.70, then **held by charge only** for 7.30 ns | |
| 1754.28 | `RB` falls: U7 (`/CE` high) and U8 (`REB` high) stay off | U14C 4.28 [R] |
| 1757.85 | `OEB` falls; cart U1 drives `$09`, valid at once | U4 E3 → /Y7 7.85 [R]; TOLZ 0 [D] |
| 2000.00 | PHI2 falls: c5's latch of `$09` | |
| 2007.85 | `OEB` rises; cart U1 stops driving | [R]; TOHZ 0 [A] |
| 2010.00 | address `$DB00` → `$09B5`; U7's `/CE` falls, its `/OE` (`RB`) still high | tAH [D] |
| | c5's latch: `$09`, driven to 2007.85, then **held by charge only** for 2.15 ns | |
| 2259.28 | U7 drives `$D1` | `RB` falls at 2254.28; tOLZ 5 [D] |

The same reads at the other settings (c4's latch):
- **Slowest:** `RB` rises at 1516.70, U7 lets go at 1536.70 (tOHZ 20); A15 rises at 1530.00. Guaranteed.
- **Typical:** `RB` at 1508.57, U7 off at 1518.57 (midpoint tOHZ 10). Guaranteed, by 8.57 ns.
- **Overlap:** U7 off at 1536.70; the cart turns on at 1757.85. No two drivers, 221 ns apart. At c5's end the cart
  lets go at 2047.60 (2053.27 with decision 5's figure) and U7 turns on at 2259.28: over 200 ns apart.
- **0X at the fastest:** the address change at 1510.00 walks through U11A, U11B, U11C, U11D and U14A, and `REB`
  falls at 1531.40 (five gates at 4.28 ns). U8 drives `$84` from 1754.28, when `RB` falls, and lets go at 2002.70.
- **Case B at the fastest:** c5's read of `$DB` from `$0072` ends exactly as c4's does in Case A, except that the
  address goes to `$0D37` and U7 stays selected.
- **Setup, slowest, on 0X:** U8's byte is valid at 1836.70, 336.70 ns into c5, against the CPU's limit of 490 ns.
  This matches the doc's "about 345 ns" with the 85 °C figures.

**What to expect from the page, then:** at the fastest setting, every read in both cases ends the same way. Its
driver stops 2.70 ns (U7, U8) or 7.85 ns (the cart) after PHI2 falls, and the bus holds the byte by charge until the
address moves at 10 ns. The page draws no difference between the read that the records show failing and the reads
that don't fail.

## The page

### What it is

- One self-contained HTML file, `buildup/gatesim/gatesim.html`: plain HTML, CSS and JavaScript with inline SVG,
  no libraries, no build step, no network. It opens from the disk in any browser.
- The engine is a pure function in its own `<script id="engine">` block: settings in, a sorted list of events out.
  Each event records its time, its line, its new state, the event that caused it and the table row whose delay it
  used. The drawing only reads that list, so the proof can run the same engine in Node.
- The whole sequence is computed in advance. It is deterministic, so stepping back is exact.

### Controls

- **Settings:** machine (0CFR, 0X); case (ROMREADS with page and Y, RMW read-back); U7 (Alliance, Hitachi); U14
  (74HC00 `54AG5VM G4`, `63ANVHK E4`, 74HCT00 `18ANHYM G4`); mode (Fastest, Typical, Slowest, Overlap); VCC;
  clock (2, 1 MHz); PHI2 skew at U14 and at the cart, in ns; and decision 15's one-wire-fix variant if the owner wants
  it.
- **Time:** a shared axis in nanoseconds. Two views: the whole sequence to scale (c2–c6, 2.5 µs at 2 MHz), and one
  edge, ±60 ns around a chosen PHI2 edge, where nearly every event falls. Default: the end of the read under study
  (c4 in Case A, c5 in Case B).
- **Stepping:** step forward and back one event (arrow keys too); play at a chosen rate (0.5, 1, 2, 5, 20 or 100 ns
  of simulated time per second, default 1); pause (space); a box to stop at every event while playing. The edge view
  follows the cursor.
- **The cursor:** a vertical line with its time. A readout lists every line's state at the cursor and when and why it
  last changed. The current event's cause chain is listed back to a PHI2 edge or a CPU output, each step with its
  delay and that figure's source.
- **The delay table:** every row's fast, typ and slow figures, the one in use, its datasheet and page, and its kind
  ([D], [M], [R], [A]). The "used" column is editable; an edited row is marked [E] and the diagram redraws. A reset,
  and a copy/paste of the edits as text, so a measured figure can be tried and sent back. Edits are also kept in the
  viewer's browser (wrapped so the page works without it).
- **The legend:** the line styles, the four source tags, and the numbered assumptions.

### The layout

An ASCII mock-up: the edge view at the default settings, with the cursor on `RB` rising after c4's PHI2 fall. The
waveform area is drawn at 0.5 ns per character.

```
+--------------------------------------------------------------------------------------------------+
| ACE gate timing -- a simulation from datasheet figures, not a measurement   [legend]             |
| Machine [0CFR: 1 MB cart v]  Case [ROMREADS lda ($3B),y v]  Page [$DB v]  Y [$00]                |
| U7 [Alliance v]  U14 [74HC00 54AG5VM G4 v]  Mode [Fastest v]  VCC [5.15 V v]                     |
| Clock [2 MHz v]  PHI2 skew: U14 [0.0] ns  cart [0.0] ns  View [edge: end of c4, +-60 ns v]       |
| |<  < event   event >  >|    [> play]  [|| pause]   rate [1 ns per s v]   [x] stop at events     |
+--------------------------------------------------------------------------------------------------+
|                 c4  $003C  $DB      | c5  $DB00  cart                                            |
| t (ns)          1490      1495      1500      1505      1510      1515      1520                 |
| CPU latch       [----- setup -------|------ hold -------]                                        |
| PHI2   U1.37    --------------------\_________________________________________                   |
| RWB    U1.34    --------------------------------------------------------------                   |
| A15    U1.25    ________________________________________/:::::::::::::::::::::  ::: tAH..tADS    |
| A14    U1.24    ________________________________________/:::::::::::::::::::::                   |
| A[12:0]         =============== $003C ==================X====== $1B00 ========                   |
| RB     U14.8    _________________________/------------------------------------  U7.22, U8.22 /OE |
| WB     U14.11   --------------------------------------------------------------  U7.27 /WE        |
| /CE    U7.20    ________________________________________/---------------------  = A15            |
| REB    U14.3    --------------------------------------------------------------  U8.20 /CE        |
| OEB  cart U4.7  --------------------------------------------------------------  flash U1.32 /OE  |
| U7 out          ##### driving $DB #######| off                                                   |
| cart U1 out     off                                                                              |
| D[7:0]          ====== $DB (U7) =========|...... $DB held, no driver .........                   |
| D5     U1.28    _________________________.....................................                   |
| D4     U1.29    -------------------------'''''''''''''''''''''''''''''''''''''                   |
| D0     U1.33    -------------------------'''''''''''''''''''''''''''''''''''''                   |
|                                          ^ cursor 1502.70 ns                                     |
+--------------------------------------------------------------------------------------------------+
| Event 5 after c4's PHI2 fall -- t = 1502.70 ns -- RB rises (U14.8)                               |
|   from: PHI2 fell at U14.10 at 1500.00, + U14C PHI2->RB 2.70 ns  [M: SCOPE.md results 4, 13]     |
|   then: U7 stops driving at 1502.70, + tOHZ 0 ns  [A: fastest; AS6C62256 max 20, no min, PDF p5] |
| c4's latch at 1500.00: $DB. U7 drove it to 1502.70; held by charge only 1502.70-1510.00.         |
|   No datasheet promises this read at these settings.                                             |
| At the cursor: PHI2 0  RWB 1  A15 0  RB 1  WB 1  U7 /CE 0 /OE 1 /WE 1  REB 1  OEB 1  D $DB held  |
+--------------------------------------------------------------------------------------------------+
| Delays (Fastest)   edited: 0    [reset]  [copy edits]  [paste edits]                             |
| part     path / figure          fast   typ    slow   used     source                     kind    |
| U14C     U14.10 PHI2 -> U14.8   2.70   8.57   16.70  [2.70]   SCOPE.md r13; SCLS181H p6  M       |
| U7       tOHZ /OE high -> off   0      10     20     [0   ]   AS6C62256 rev 1.2 PDF p5   A       |
| U7       tOH after an address   10     32.5   55     [10  ]   same                       D       |
| cart U4  E3 -> /Y7 (OEB)        7.85   15.70  22.60  [7.85]   74HC_HCT138 Rev 10 p7      R       |
| ...                                                                                              |
+--------------------------------------------------------------------------------------------------+
| Legend: ---/___ driven  ''''/.... held, no driver  XXXX changing  !!!! two drivers  ::: window   |
| D datasheet (document, page)  M measured (SCOPE.md)  R fastest rule  A assumption  E edited      |
| Assumptions 1-9 ...                                                                              |
| AC6502 . A.C. Wright . (c) 2026 A.C. Wright Design                                               |
+--------------------------------------------------------------------------------------------------+
```

### Where it lives

**Recommended (decision 14): both.** The master is `buildup/gatesim/gatesim.html`, beside its working files and
proof scripts, where the owner can open it from the disk. A private Artifact is published from that same file once
the proof passes, so it can be opened from anywhere. The Artifact starts private. Any later change is made to the
file and republished to the same link. The page names the family, author and holder in its footer: "AC6502 · A.C.
Wright · © 2026 A.C. Wright Design".

## The proof, before the owner relies on it

Each check's pass rule is fixed here, before anything is built.

- **P1. Connections.** `gatesim/netcheck.py` compares every connection the page models (a JSON block in the page)
  with `nets.json`, the Rev 1.0 PCB's pad nets and the cart's netlist (`gatesim/flashcart-rev1.0.net`). Pass: no
  difference.
- **P2. Logic.** For every address in the cycles, and for a sweep of all 256 high bytes, the engine's settled
  decode outputs equal these functions, written from the netlist rather than from the page's code:
  - `REB` = NOT((A15·A14·HRDB) + (A15·/A14·A13));
  - `OEB` = NOT(A15·A14·RWB·PHI2);
  - `CE2B` = NOT(/A13·B6), and `CE1B` = NOT `CE2B`;
  - FAn = A13 + B(n−13);
  - U7 `/CE` = A15, `RB` = NOT(RWB·PHI2), `WB` = NOT(PHI2·/RWB).

  Pass: equal everywhere.
- **P3. Hand-worked cases.** `gatesim/expected.md` is written by hand from `delays.csv` before the engine exists, as
  the worked example above is. It covers:
  - Case A on 0CFR and on 0X, in all four modes;
  - Case B in Fastest and Slowest;
  - about fifteen edges each, every figure with its arithmetic.

  `gatesim/check.mjs` runs the page's engine in Node for the same settings. Pass: every edge within 0.01 ns.
- **P4. Every gate's delay.** For every event that a gate or memory produced, its time minus its cause's time equals
  that row's figure in use. Run over every mode, machine, case, U7, U14, clock and VCC level. Then each row is edited
  by +1 ns in turn. Pass: only that row's events and those downstream move, each by exactly 1 ns, except where a min
  or max now picks another path; each such case is listed and checked by hand.
- **P5. The cycles.** The modelled addresses, RWB and bytes against `checker-A.lst` (lines 421–430 and 809–811), the
  pinned images (`$DB00` holds `$09` in the cart's bank 0 and `$84` in BIOS 2.2.0), and the W65C816S Table 5-7 rows
  (p39, note 4, p43). Pass: all agree.
- **P6. The bus model,** on built-in test cases that aren't drawn by default:
  - a release with nobody else on the bus gives "held";
  - two drivers with different values give "two drivers";
  - a change inside the hold window gives "undefined";
  - a release inside the window gives "held by charge only";
  - a release after it gives "guaranteed".

  Pass: each gives its reading.
- **P7. Review.** A fresh agent that hasn't seen the theories checks the page against this plan alone, as the checker
  was reviewed; its findings and the fixes go in `gatesim/REVIEW.txt`. Then the owner checks three edges of their
  own choosing against `expected.md` with a calculator.
- **P8. Wording.** `check.mjs` searches the page's text for "cause", "because of the fault", "explains", "proves",
  "fix" and "fails". "Because" is allowed only in an event's own cause chain, where it names the edge that caused an
  edge. Pass: no other hits.

Nothing is published until P1–P8 pass.

## Decisions for the owner

1. **What "fastest" means for a gate with no published minimum.** Choices:
   - (a) half the typical at the chosen VCC, 25 °C, 50 pF;
   - (b) the typical at 6 V: 8 ns for the 74HC00, slower than U14 measured;
   - (c) Nexperia's 5 V, 15 pF typicals, published for the cart's parts only (6–14 ns);
   - (d) 0 ns, which the datasheets allow, but then every gate switches together and the order is lost.

   **Recommended: (a),** labelled [R]. It is just under the fastest gate measured on this board.
2. **U14C's PHI2-to-`RB` delay in the fastest setting.** **Recommended: the measured 2.70 ns** (`54AG5VM G4`, at
   1.4 V, SCOPE.md results 4 and 13), with its caveats on the page. The rule's 4.28 ns, and the other two chips'
   measured figures, stay as choices. Only `RB` rising was measured; `RB` falling uses the rule.
3. **Fastest for the memories' and the CPU's one-sided figures:**
   - releases (tOHZ, tCHZ, TOHZ, tDF) at 0 ns;
   - holds and turn-ons (tOH, tOLZ, tCLZ and the flash's) at their published minimum;
   - access times valid as soon as the output drives;
   - the CPU's lines move at tAH, 10 ns;
   - tDSR and tDHR fixed at 10 ns in every mode.

   **Recommended: as listed,** each tagged on the page.
4. **Typical where none is published** (every memory figure, tAH to tADS). **Recommended: the midpoint of fast and
   slow,** tagged [A]. The other choice is the slow figure.
5. **Slowest.** **Recommended: the 25 °C maxima** (the bench is at room temperature), with the −40 to 85 °C figures
   in the table. For the cart's U4 E3 → /Y7, Nexperia's PDF prints 20 ns at 4.5 V, which looks like a misprint (its
   6 V figure is 26 ns). **Recommended: use 30 ns, its address-input maximum, in the slowest setting,** and tag it
   [A]. This changes only the Slowest and Overlap views.
6. **The modes.** **Recommended: Fastest (default), Typical, Slowest and Overlap,** each with a note saying which
   race it is the worst case for.
7. **VCC.** **Recommended: a selector from 4.5 to 6.0 V, default 5.15 V, the bench levels marked,** moving only the
   74HC/HCT figures by linear interpolation; the memories, the CPU and the measured figures fixed. The page shows
   how little the glue moves across the sweep in this model.
8. **PHI2 skew.** The 500–600 mm PHI2 tree was never measured at U1 pin 37. **Recommended: two editable fields,
   U14 against U1 and the cart against U1, default 0 ns,** labelled "not measured". (The doc rules out PHI2's layout
   as the cause; the field is about timing only.)
9. **Machines and cases.** **Recommended: 0CFR (default) and 0X; Case A, ROMREADS (page `$DB`, Y `$00` by default),
   and Case B, the RMW read-back;** cycles c2–c6 of each.
10. **Data lines.** **Recommended: the D0–D7 bus row, plus traces for D5 and D4** (0 read as 1 in nearly every
    record) **and D0** (1 read as 0 on page `$FD`, and in the `$FE` reads). Any other bit can be switched on.
11. **The U7 choice.** **Recommended: offer the Alliance (default) and the Hitachi,** with the HM62256B-7 figures
    and the note that the exact sheet wasn't found. In the fastest setting both release at 0 ns, so the page shows
    them differing only in tOH (10 against 5 ns) and in their maxima.
12. **1 MHz.** **Recommended: include it,** with its note that nothing near a PHI2 edge moves.
13. **A count of lines switching.** A row counting how many address and data lines change in each 5 ns slot, as a
    number with no reading attached. The doc's open candidates include coupling and ground bounce, which the page
    can't model. **Recommended: include it, off by default.**
14. **Where it lives.** **Recommended: the file in `buildup/gatesim/` as the master, and a private Artifact
    published from it** once P1–P8 pass.
15. **The one-wire-fix variant.** The page models the board as built. The doc's subject is Rev 1.1's change: U7 pin 22
    from U14 pin 6. **Recommended: offer it as a setting marked "not as built: Rev 1.1, change 10", off by default,**
    so the doc's diagram can be seen gate by gate. Leaving it out is the other choice.
16. **Who signs off the proof.** **Recommended: a fresh agent's review (P7), then the owner's three-edge check,**
    before the Artifact is published.

## Points where the record differs from the brief, or from itself

- **1 MHz has been tested, with the old tools.** On 2026-11-21 the ACE at 1 MHz failed with the 1 MB cart, 1,134 to
  2,302 a run, with a 74HCT00 in U14. It read 0 in two runs without a cart (archive/p11/CART-READS-2026-11-21.md;
  the doc's *At a glance*). The build-up has never run at 1 MHz (A21).
- **One gate delay has been measured.** U14's PHI2 to `RB`, on three chips (SCOPE.md results 2–6 and 13). Nothing
  else has been. The doc's "No scope has ever measured these times" predates SCOPE.md.
- **The `$FE` reads.** On page `$CF`, `$FE` is D5, D4 and D0 changed (XOR `$31`). On `$D7` it is D5, D3 and D0 (XOR
  `$29`), so D3 is read as 1 too. The raw logs hold 406 on `$CF` and 22 on `$D7` (`gatesim/records-tally.txt`).
- **The no-cart machine's pointer reads.** On 0CFRX, page `$DB` was read as `$00` 13 times. BIOS 2.2.0's page `$FB`
  holds `$00`, so these fit the same D5 reading of the pointer byte, with U8 answering.
- **The counts agree.** `$DB` read as `$FB` 2,168 times, `$D7` as `$F7` 1,313, `$CF` as `$EF` 491, `$EB` as `$FB`
  441, `$FD` as `$FC` 8, in every run folder's raw R lines, counted or not.
- **"The page byte one or two cycles before."** It is one cycle (see *The cycles*).
- **The doc's claims table is older than 0X's fail.** It still shows "The RTC is needed" as Supported and "The base
  with the Alliance fails on its own" as Not shown. A20 and A21 (2026-11-26) overtake both. This plan follows
  BUILDUP.md where they differ and leaves the doc alone.
- **"The failing bit follows the RAM chip"** is in BUILDUP.md's *Where this comes from*, but the doc's table marks it
  Not shown. What the record shows is that the fault follows U7: the Hitachi was clean in 6 runs of 6 where the
  Alliance failed (A21). The plan says only that.
- **"At the end of a read from main RAM whose next cycle goes to ROM, the cart or IO"** (BUILDUP.md) is marked Ruled
  out as "every failure has the shape" in the doc. The RMW and PLA misses had an opcode fetch from RAM next, and the
  same holds for Case B. "The shape alone sets the rate" is Ruled out too. The page treats both cases alike.
- **The doc's timing widget is titled "the one-wire fix guarantees 20 ns".** Its own claims table rules that out when
  the next read leaves RAM, and a correction sits under the widget. The page builds in neither claim.
- **The sweep.** `0cfr495` first closed clean in two runs, then failed on its repeat. Under A21 that first clean means
  only "not seen in two runs", so "failed at every level" holds.

## Risks and unknowns

- **The page can look like an answer.** Its fastest view will show every read held by charge only. That is
  equally true of the reads that fail and the reads that don't, and P8's wording check keeps the page from saying
  more.
- **The fastest figures are mostly rules, not data.** Only U14C's is measured, and that from U2 pin 25, not the CPU's
  pin 37.
- **The Hitachi's exact datasheet isn't in hand.** Its figures are the HM62256B-7's, from a third-party copy.
- **The cart's U4 E3 figure** may be a misprint (decision 5).
- **The W65C02S datasheet has no cycle table.** The read order rests on the W65C816S's Table 5-7, whose notes say
  which apply to the W65C02S.
- **The model leaves out every load but by mode,** so 0CFR's U18 and CF card, and the 1 MB cart's second flash,
  change nothing in it.

## Working files (`buildup/gatesim/`)

| File | What |
|---|---|
| `nets-ace-rev1.0.txt` | the modelled parts' pins and nets, from `nets.json` |
| `pcb-pads-rev1.0.txt` | the same pins' pad nets in the Rev 1.0 PCB, all matching |
| `flashcart-rev1.0.net`, `nets-flashcart-rev1.0.txt` | the Flash Cart Rev 1.0 netlist (exported from a scratch copy) and its pins |
| `nets-rampatch-rev1.1.txt` | every net of the RAM Patch 1.1 |
| `cycles.txt` | the two cases' bus cycles, sources and changing lines |
| `delays.csv` | every delay with its published figures, page, rule, and fast, typ and slow values at 5.15 V |
| `records-tally.txt` | ROMREADS first reads by page and value, from every raw log |
| `ds/` | `w65c816s.txt` (fetched today), `hm62256b-rev6.0-1997.txt`, `sn74hct00-scls062f.txt`, and `SOURCES.txt` |

To come once the plan is approved: `gatesim.html`, `expected.md`, `check.mjs`, `netcheck.py` and `REVIEW.txt`.
