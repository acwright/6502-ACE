> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.
# Theories for the Alliance read fault, after RAMRIG T1 (2026-11-28)

**What this is.** An analysis for the owner. It ranks the theories that could make an Alliance AS6C62256 turn one bit
wrong 33–38 ns after PHI2 rises on the ACE and the KIM, but not on the RAMRIG breadboard. Every theory is a hypothesis,
not a finding. Each has one A/B/A test, with its readings fixed here, before anything runs.

**What it changed:** nothing. It read the record, the boards' KiCad files (KiCad's bundled Python, read only) and the
scope captures already on disk, and wrote only this file. The BRK run was in progress while this was written; it is
not used as a result anywhere below.

**Evidence tiers** (owner, 2026-11-27): tier 1 is the scope data (SCOPEROM), tier 2 the strip-down (BU2, sittings 1–3,
with the VCC sweep), tier 3 everything else. The rig's own runs and captures aren't placed yet; they are marked "rig".
Each fact below names its tier.

---

## In short

**The ranked theories:**
1. **The Alliance upsets its own read when its outputs drive a heavy bus** (the leading theory). The charging current
   of 5–7 outputs rising together moves the die's internal supply. The chip's read path re-evaluates during that
   disturbance, and its weakest I/O settles to its preferred value and holds it.
   - It fits every tier 1 and tier 2 fact, and the rig's clean T1.
   - Its test is new (NT-A): put a buffer between the RAM's data pins and the ACE's bus.
2. **The same upset, set by the RAM's supply loop rather than by its load.**
   - Both boards have the same decoupling layout at the RAM, and the rig's isn't recorded.
   - Its test is new (NT-C), and runs on the rig.
3. **The 65C02's address timing.** On both boards the address changes 5–27 ns after `/OE` rises at the RAM. On the rig
   it changes 58 ns or more after.
   - This is the one bus-protocol difference the rig didn't reproduce.
   - Its test is new in method (NT-B): a PHI2 delay into the rig's 74HC00. The question itself is RAMRIG's first
     *If T1 is clean* option.
4. **Board-level coupling or a ground shift into one of the RAM's inputs.** This is weakened by today's measurements.
   Its test is in the record (H4, A1).
5. **The supply level** (H6). This is weakened, because T1 ran at 4.97 V, inside the range that failed on the ACE. The
   owner's BRK run is its test.

**Measured today from the captures on disk (new, rig and tier 1):**
- **The rig's bus is lighter.** The same 2625's 1s rise from 1 V to 3 V in 4.7 ns on the rig, against 7.2 ns on the
  ACE.
- **The rig's pins aren't quieter.** Its overshoot is the same, its undershoot is deeper, and a quiet line bounces
  more.
- **Nothing on PHI2 at the CPU's pin comes before a miss.** In 42 of the 43 miss captures, PHI2 differs from the good
  reads only after the data lines do. The odd one out is L6's, where the failing read's D5 rose like the good reads'
  and PHI2 didn't differ at all.
- **The KIM and the ACE share no input-beside-data trace run** that the failing bits would need. They do share the
  same decoupling layout at the RAM.

**Verdict:** there is one solid new test, worth one sitting. **NT-A runs first: the Alliance on a buffered interposer
in the ACE's U7 socket.**
- The ACE fails within minutes with the 2625. NT-A changes only the load on the RAM's data pins.
- Its result splits the theories in two: theories 1 and 2 predict clean, and theories 3, 4 and 5 predict a fail.
- NB and NC follow from its result.

Details are in section 8.

---

## 1. What this analysis measured (new)

These are new readings of data already in the record. No bench time was used.

### 1a. The same Alliance on the rig and on the ACE: edges and levels

- **The method:** RAM-DATASHEETS.md's. Every reference capture was used.
- **The cycles counted:** where D5 at the RAM's pin 17 (CH3) was driven low in the cycle before and high in this one,
  and its first 0.5 V crossing came before 32 ns, so the RAM drove it.
- **The timing reference:** PHI2's 2.5 V rise.

| Leg | Chip | 0.5 V | 1.5 V | 2.5 V | 1 V → 3 V | Highest level, 0–100 ns | Reads |
|---|---|---|---|---|---|---|---|
| ACE L1 | 2303 | 20.8 ns | 23.5 | 26.5 | 6.9 ns | 6.2 V | 1,218 |
| ACE L8 | 2303 | 20.8 | 23.4 | 26.4 | 7.3 | 6.2 | 1,349 |
| ACE L4 | 2625 | 21.3 | 24.1 | 27.4 | **7.2** | 6.0 | 968 |
| ACE L2 | Hitachi | 22.0 | 35.0 | 42.8 | 20.3 | 5.0 | 1,314 |
| Rig T1 | 2625 | 12.8 | 19.7 | 21.2 | **4.7** | 5.8 | 1,344 |
| Rig BC | Hitachi | 13.2 | 18.4 | 24.8 | 12.3 | 5.0 | 882 |

Medians are shown; ranges were computed too. The ACE rows reproduce RAM-DATASHEETS.md's table (lines 191–200).

| Leg | Chip | Lowest level on the RAM's own falling edges, 0–100 ns | Quiet line (low in both cycles): highest level 15–60 ns |
|---|---|---|---|
| ACE L1 / L4 | 2303 / 2625 | −0.69 / −0.64 V | 0.3 V (to 1.2 V) |
| ACE L2 | Hitachi | −0.34 V | 0.3 V |
| Rig T1 | 2625 | **−1.62 V** (−2.26 to −1.23) | **0.7 V** (to 1.1 V) |
| Rig BC | Hitachi | −0.39 V | 0.9 V |

**What this shows (rig data, measured with the same probes and method):**
- **The rig loads the RAM less.** The same chip's 1s rise about 1.5 times faster there. A driver that slows under
  load is driving more capacitance.
- **The rig's pins are not quieter. They are noisier.**
  - Its overshoot is the same, about 0.8 V above VCC at the probe (5.8 V at 4.97 V, against 6.0 V at 5.16 V).
  - Its undershoot is more than twice as deep.
  - A quiet line bounces about twice as high.
  - So any theory that needs more noise at the RAM's pins than the rig gives is weakened by T1.
- **The caveat.** The 15 cm ground clips exaggerate every level here, and their geometry differs between the rig and
  the ACE. The rise times and the medians across about a thousand reads are the readings to trust.
- **The turn-on times aren't like for like.** On the ACE, CH1 is PHI2 at U1 pin 37. On the rig it's at the 74HC00's
  pin 10, which the Mega drives over a short wire.

### 1b. PHI2 at the CPU's pin, on the failing read against the good reads

- **The method:** all 43 miss captures (L1 2, L4 20, L4b 2, L6 1, L8 18).
  - CH1 (PHI2 at U1 pin 37) was interpolated at 1 ns steps from 6 to 60 ns after its 2.5 V rise.
  - The failing read's cycle was compared with the median of the good `$3C` reads 16 cycles apart in the same
    capture.
- **From 6 to 26 ns** (before the RAM's outputs turn on): the failing cycle differs by no more than the good reads
  differ among themselves, 0.04–0.08 V. That holds in all 43.
- **From 26–38 ns on**, the failing cycle differs by 0.2–0.8 V in 42 of 43. When it starts depends on the miss:
  - **On the D5 misses** it starts at 30–38 ns, when the wrong D5 rises.
  - **On the D0 and D4 misses** it starts at 26–30 ns. There the failing read's correct D5 rose at 27 ns, while the
    good reads' D5 rose at 40 ns.
  - **L6's one capture** is the exception, with no difference (0.08 against 0.07 V). There the failing read's D5 rose
    at the same time as the good reads'.
  - **The two L4 windows where one good read also deviated** (captures 18 and 31) hold good reads that rose early,
    like the failing read.
- **So the PHI2 difference is coupling from D5 into PHI2, after the fact.** D5 and D4 run beside PHI2 for 43 mm on the
  ACE (SCOPE.md line 435). Nothing on PHI2 at the CPU's pin comes before a failing read, within 4 ns samples and these
  probes (tier 1, re-read).
- **The probed bit before the read is the same too.** During PHI2-low before the failing read it holds the same level,
  with the same peak-to-peak noise, as before the good reads, in every capture. Nothing else drove the probed line in
  the half-cycle before.

### 1c. L4's references taken between misses

- **When they were taken** (`logs/scoperom-2026-11-27/L4/events.csv`): reference captures 20 (19:43:49) and 34
  (19:48:47) came 20–46 s from the nearest miss, during the densest run of misses in the record.
- **What they show:** no fall-back, like every reference (RAM-DATASHEETS.md lines 240–247).
- **What it rules out:** a condition lasting tens of seconds doesn't explain why references never fall back (tier 1,
  re-read).
- **What it can't rule out:** a condition lasting milliseconds. Neither can the page explanation (H8) be told apart from
  it here.

### 1d. The boards' layout at the RAM

Measured with pcbnew from the Rev 1.0 PCBs, which match what was made (6502-ACE and 6502-VCS `REVISIONS.md`).

| | ACE Board Rev 1.0 (U7) | VCS Main Board Rev 1.0, the KIM's board (U2) |
|---|---|---|
| Board | 335 × 250 mm, 2 layers, GND pour on both | 100 × 100 mm, 2 layers, GND pour on both |
| D0–D7 track | 578–653 mm each, 21–26 vias, 14 pads | 139–163 mm each, 3–5 vias, 5 pads |
| `RB` (the RAM's `/OE`) | U14.8 to 5 loads, 381 mm, 12 vias | U5.3 to 2 loads (U2, U3), 70 mm |
| `A15` (the RAM's `/CE`) | 272 mm, 7 loads | 133 mm, 6 loads |
| The RAM's nearest decoupling | C16, 100 nF: VCC pad 3.9 mm from pin 28; GND pad 42 mm from pin 14, through the pour | C3, 100 nF: VCC pad 3.5 mm from pin 28; GND pad 37 mm from pin 14, through the pour |
| VCC | 0.40 mm tracks, no VCC pour | 0.50 mm tracks, no VCC pour |
| Input tracks beside data tracks (same layer, gap ≤ 0.6 mm) | A8–D2 19 mm; WB–D7 13 mm; RB–D5 11 mm; RB–D1 8 mm; A1–D3 8 mm; A1–D2/D6 3 mm | A2–D0 32 mm; A1–D3 19 mm; A6–D6 14 mm; A3–D3 11 mm; A3–D4 6 mm; A1–D2 4 mm; A15–D3 3 mm |

- **The decoupling layout at the RAM is the same on both boards:** a 100 nF close to pin 28, and a ground return of
  about 40 mm through the pour.
- **The trace runs share only A1 beside D2 or D3.** The failing bits differ between the boards and follow the chip.
  So no common trace coupling explains both boards.

### 1e. The part itself

- **Alliance's PCN 20210125/SM** (25 January 2021, fetched from Digi-Key's mirror) withdrew ZMD's "A" design
  (AS6C62256A-70, U62256A). It names the AS6C62256-55PCN, Alliance's "non-A" design, as its replacement.
- **All three Alliance chips in the record are -55PCN:** 2039, 2303 and 2625.
- **What it can't say:** whether the non-A die changed between 2020 and 2026. Nothing in it describes the die's
  internals.

---

## 2. The facts every theory must meet

| # | Fact | Tier | Where |
|---|---|---|---|
| F-a | The ACE fails: every Alliance leg | 1; 2 | SCOPEROM.md lines 6–13; BUILDUP.md A21, A24 |
| F-b | The KIM fails: 2–54 a run, D2, with its own 2039; D4 with the 2303 | 3 | P11-RESULTS.md line 23; STABILITY.md lines 205, 213–217 |
| F-c | The bit follows the chip: the 2303 on D5 and D4; the 2625 on D0 and D5; the 2039 on D2 | 1 (2303, 2625); 3 (2039, the KIM) | SCOPEROM.md; L4/bench.md; STABILITY.md line 46 |
| F-d | Direction by bit: D5, D4 and D2 read 0 as 1; the 2625's D0 reads 1 as 0 | 1; 2 | L4b/bench.md lines 30–45; STEPS.md erratum (line 171) |
| F-e | The wrong value starts at 33–38 ns. The right value comes first (D0 at 28 ns; D5 low) | 1 | RAM-DATASHEETS.md lines 260–270 |
| F-f | Held to PHI2's fall, about 210 ns, with the inputs steady | 1 | RAM-DATASHEETS.md F9 |
| F-g | R1: the RAM drives it (5.2 V at both pins) | 1 | SCOPEROM.md line 20; L1/first-look.md |
| F-h | The fall-back on good reads near a miss: recovery at 39–43 ns; on the `$3C` and `$F6` reads, never the `$BF` read, never in a reference | 1 | RAM-DATASHEETS.md lines 228–277 |
| F-m | On a failing read, a correct 1 rises at 27–28 ns with no fall-back (26 of 26) | 1 | RAM-DATASHEETS.md lines 260–262 |
| F-i | The Hitachi is clean | 1 (L2); 2 (6 of 6); 3 (the KIM 0, 0) | SCOPEROM.md; BUILDUP.md A21; STABILITY.md line 216 |
| F-i2 | The Hitachi's 1s rise about three times more slowly (20.3 against 6.8–7.3 ns) | 1 | RAM-DATASHEETS.md lines 196, 205–207 |
| F-j | The one-wire fix still fails: 28 and 15 | 3 | SCOPE.md results 8 and 11 |
| F-k | The 74HCT00 still fails (L6) | 1 | SCOPEROM.md line 12 |
| F-l | The rig, T1: clean, 896,716,800 checked reads | rig | `logs/ramrig-2026-11-28/T1/bench.md` |
| F-n | Every RAM-data miss had `$00` on the bus before it | 2 | RAMRIG.md line 68 |
| F-o | Loads raise the rate: "the fault shows more often with" the cart, the latches, the RTC and the CF card. The 1 MB cart (two flash chips) failed where the 512 KB cart (one) was clean, in 4 runs of 4 | 2 | BUILDUP.md A21 (lines 979–986); STEPS.md lines 134–137 |
| F-p | The VCC sweep: every level from 4.85 to 5.15 V failed; 4.75 V wasn't seen to fail in 4 runs | 2 | BUILDUP.md lines 1076–1088 |
| F-q | 1 MHz, with the cart and a CF card: the same pointer misread | 3 | STABILITY.md lines 231, 235; CART-READS-2026-11-21.md |

---

## 3. The data bus and the RAM's control lines, board by board

Pin structures come from the datasheets in `logs/reviews/ratings-2026-11-26/txt/`, unless marked otherwise.

### ACE Board Rev 1.0

**The machine SCOPEROM ran:** everything fitted, the CF card in, no cart.

The D0–D7 loads (Rev 1.0 netlist, `gatesim/nets-ace-rev1.0.txt` lines 37–44; the PCB agrees):

| Part | What it is at the data pin | Source |
|---|---|---|
| U1, W65C02S | CMOS input (bidirectional), 5 pF. No bus-hold: the only internal pull-up is RDY's | `w65c02s.txt` lines 506, 1657–1660 |
| U7, AS6C62256 | CMOS push-pull three-state output and input, 8 pF | `as6c62256.txt` lines 279–282 |
| U8, AT28C256 | CMOS three-state output and input: CIN 4–6 pF, COUT 8–12 pF. Deselected by `REB` during RAM reads | `at28c256.txt` lines 336–340 |
| U4, R6551AP | Rockwell's NMOS ACIA: NMOS three-state data bus | `rockwell1987.txt`, its NMOS section |
| U2, W65C22N | WDC CMOS VIA | BUILDUP.md |
| U3, PICO9918 PRO | Its socket side: a 74HC245 drives out, and a 5 V-tolerant 74LVC245 receives. So it shows one CMOS three-state output that is off, and one LVC input with no clamp to its 3.3 V rail | 6502-PICOVDP `DESIGN.md` lines 506–507 |
| U9, ARMSID | A microcontroller-based SID that drives the bus on its select alone (firmware 2.8 on). Its pin structure isn't in the record | SCOPE.md line 432; unverified |
| U15, AS6C4008 | Alliance CMOS SRAM; `/OE` on `RB` too. Read clean in `bankreads` (tier 3) | BUILDUP.md A7 |
| U18, DS1511Y | CMOS, CIN 10 pF; `/OE` on `RB` | `ds1511.txt` line 313 |
| U21, U22, 74HC573 | CMOS latch inputs with clamps to VCC and GND, about 3.5 pF | — |
| J21, the CF adapter and card | D00–D07 are type I1Z/OZ3: a CMOS input with no pull-up or pull-down, and a three-state output | `cfspc2.txt` lines 1508–1518, 1960–1970 |
| J17, the cart slot | Empty in SCOPEROM. In the build-up, the 1 MB cart's two SST39SF040s (CI/O 12 pF each) and its bank latch | `sst39sf040.txt` line 630 |
| J18, the bus header | A stub | — |

**The RAM's control lines:**
- **`/OE` = `RB`:** U14 pin 8, a TI SN74HC00N in a DIP. It also goes to U8, U15, U18 and J21.
- **`/WE` = `WB`:** U14 pin 11. It also goes to U15, U18, J21 and the RAM Patch.
- **`/CE` = A15:** straight from U1. It also goes to U11, U16, U19, J17 and J18.

**0X, the base that failed in BU2, has a lighter bus:** U1, U4, U7 and U8, plus the empty sockets and the empty CF
adapter. The traces are the same.

### The KIM in 2026-11-10's runs

**The machine:** a VCS Main Board Rev 1.0, a COB Backplane Helper Rev 1.0 and a COB Serial Card Rev 1.0
(STABILITY.md line 25). It wasn't a KIM Board: the KIM Board 1.0 was never built (P11-RESULTS.md line 23).

| Part | What it is at the data pin |
|---|---|
| U6, W65C02S | As on the ACE |
| U2, AS6C62256 | As on the ACE |
| U3, AT28C256 | As on the ACE |
| J9 (card slot), J10 (bus header) | Stubs |
| The Backplane Helper's J1 and J2 (two card slots) and J3 | Stubs; no parts on the data bus |
| The Serial Card's U3, a 6551 | Which 6551 ran that day isn't recorded |

**The RAM's control lines, the same circuit as the ACE's:**
- **`/OE` = `RB`:** U5 pin 3, a surface-mount 74HC00 (lot unknown), to U2 and U3 only.
- **`/WE` = `WB`:** U5 pin 6.
- **`/CE` = A15:** straight from U6.

### The rig

- **The data bus:** the AS6C62256, and the ATmega2560's PF0–PF7, through the Mega's header, the breadboard strips and
  jumper wires.
  - The PF pins are CMOS Schmitt inputs, with clamp diodes to VCC and GND.
  - The firmware turns the pull-ups (PUD) and JTAG off (RAMRIG.md lines 118–119).
  - The probes sit on D5.
- **The control lines:** `/OE` and `/WE` come from the ACE's own U14 over breadboard links. `/CE` comes from the
  Mega's PC7.

### Load estimate

These are estimates from the pin capacitances above and typical trace capacitance, not measurements.

| Machine | Per data line | Ranking |
|---|---|---|
| The rig | about 25–40 pF | lightest |
| The KIM | about 50–70 pF | heavier than the rig |
| The ACE's 0X | about 70–100 pF | heavier again |
| The ACE as SCOPEROM ran it | about 150–200 pF | heaviest |

Section 1a's rise times confirm the ends of this ranking: the rig and the ACE as SCOPEROM ran it.

---

## 4. The theories, ranked

### Theory 1 (hypothesis): the Alliance upsets its own read when its outputs charge a heavy bus

**The mechanism, in plain words:**
- When `/OE` turns the outputs on, every 1 in the page byte turns its PMOS pull-up on together. In the failing reads
  the bus held `$00`, so 5–7 outputs rise at once (F-n).
- The current comes in through the package's VCC lead, bond wire and socket. Each output charges its share of the
  bus.
- The die's internal VCC sags, and its GND moves with the crowbar current, by an estimated 0.5–1 V for a few ns. This
  is an estimate: a few tens of mA per output on a 100–200 pF line, and about 10–20 nH of lead and socket.
- The sense amplifiers, the data latches and the input buffers all sit on those same internal rails.
- If the Alliance's read path re-evaluates during that disturbance, the I/O with the largest built-in offset settles
  to its preferred value. That I/O can be 0-preferring or 1-preferring, set when the die was made.
- The latch then holds the wrong value until the next real address change, or until `/OE` rises.
- **Two internal routes would do it.** The sheets describe neither (RAM-DATASHEETS.md F9):
  - an input buffer, referenced to the bounced rails, glitches and starts a new internal access, as an
    address-transition detector would;
  - an internal latch, timed from `/OE`, samples its data line during the disturbance.
- **The good reads that fall back** are, under this theory, the same re-evaluation ending correctly at about 40 ns.

**What it explains:**
- **R1, the hold and the onset** (F-g, F-f, F-e; tier 1). The value comes from the chip's own latch, so the RAM drives
  it at full level and keeps it. The disturbance follows the outputs' turn-on at 21–22 ns, and a new decision lands at
  33–38 ns.
- **The fall-back** (F-h, tier 1): the same path to about 38 ns, then recovery in good reads and a stuck bit in a miss.
  RAM-DATASHEETS.md lines 263–265 show the shared path in L4b.
- **The bit and its direction follow the chip** (F-c, F-d; tiers 1 and 3). Per-I/O offsets are fixed per die, so the
  2625 can read D0 1 as 0 and D5 0 as 1 at the same time.
- **The Hitachi is clean** (F-i, F-i2; tier 1). Its 1s rise three times more slowly and don't overshoot, so it draws
  about a third of the current change. It is a different 5 V die, with VIL 0.8 V.
- **`$00` before** (F-n, tier 2): the most lines rise together.
- **More loads raise the rate** (F-o, tier 2), most plainly the second, deselected flash chip of the 1 MB cart.
- **The rig is clean** (F-l, rig). Its load is measurably lighter (section 1a) and the chip is the same.
- **The KIM fails** (F-b, tier 3). Its bus is a PCB bus with a CPU, ROM and ACIA: heavier than the rig's, by estimate.
- **The 74HCT00 still fails** (F-k, tier 1): the gate isn't part of the mechanism.
- **The one-wire fix still fails** (F-j, tier 3). The outputs still switch from `$00` to the page byte, during PHI2-low
  after the address change, and a wrong value latched then would be held through PHI2-high.
- **1 MHz with the cart fails** (F-q, tier 3). The event is tied to the outputs turning on, not to the cycle length.

**What it struggles with:**
- **The `$BF` read and the references never fall back** (F-h, tier 1).
  - The `$BF` read is `$00` to `$BF`: seven lines rise, in the same windows.
  - The references are `$00` to `$FE`: seven lines rise.
  - So the number of rising lines can't be the whole story. Something specific to the address or the stored data must
    add to it.
  - For example, which input sits closest to its threshold at `$003C` against `$0215`, or a column-specific margin.
    This is the theory's weakest point.
- **In a failing read, the other probed 1 rises cleanly** (F-m). Under a common disturbance, that bit might be expected
  to fall back as it does in the good reads nearby.
- **The internal routes are assumed.** No sheet describes an address-transition detector or an output latch.
- **The KIM's load hasn't been measured.** The theory needs the KIM above some level that the rig is below.

**Its test (new): NT-A, the buffered interposer on the ACE** (section 8).
- Theory 1 predicts clean with the RAM's data pins behind the buffer.
- It is also the test that separates theories 1 and 2 from theories 3 to 5.

### Theory 2 (hypothesis): the same upset, set by the RAM's supply loop rather than by its load

**The mechanism:**
- It is theory 1's on the die.
- The board-side factor is the impedance between the RAM's pins 28 and 14 and its nearest store of charge, not the bus
  load: how far the current has to travel to the decoupling capacitor and back.

**What it explains:**
- **Both boards fail with the same layout at the RAM** (section 1d). On each, a 100 nF sits 3.5–3.9 mm from pin 28, but
  its ground returns about 40 mm through the pour to pin 14.
- **The rig may be cleaner.** RAMRIG.md line 85 asks for 100 nF across the RAM's own supply pins, so it could be
  better decoupled. Where the capacitor actually sits on the breadboard isn't recorded (`wiring/bench.md`, stage 1).
- **The Hitachi and the HCT** are explained as in theory 1.

**What it struggles with:**
- **The tier 2 load effect** (F-o) needs theory 1's lever. Loads elsewhere on the bus don't change the RAM's own
  decoupling.
- **The rig's quiet line bounces more** at the RAM's pin (section 1a). So by that one view, the rig's supply isn't
  quieter at the chip.

**Its test (new as a test; its lever is H2(c)'s): NT-C, the boards' decoupling layout copied onto the rig** (section
8).

### Theory 3 (hypothesis): the 65C02's address timing, which the rig doesn't reproduce

**The mechanism:**
- On both boards, A0–A2 change 10–30 ns after PHI2 falls (W65C02S tAH, tADS). `RB` rises 2.7–5 ns after PHI2 falls
  (SCOPE.md result 13).
- So the RAM's next access, `$003B` to `$003C`, starts 5–27 ns after `/OE` rises. That is while its outputs are still
  switching off (tOHZ up to 20 ns), with A0, A1 and A2 skewed.
- The chip's internal access could be left marginal, and the next `/OE` turn-on would expose it.
- On the rig, A0–A7 change 62.5 ns after PHI2 falls, which is about 58 ns after `RB` rises (RAMRIG.md lines 160–162).

**What it explains:**
- The ACE and the KIM both have 65C02 address timing (F-a, F-b).
- The rig's clean T1 (F-l).
- The 74HCT00 (F-k): `RB` rises a few ns later, still inside the window.
- The one-wire fix (F-j): the outputs stay on through the address change.
- The Hitachi, only by a different die (F-i), which isn't a mechanism.

**What it struggles with:**
- **The right value comes out first** (F-e). A state left marginal 250 ns earlier should show from the moment the
  outputs turn on, not 10–15 ns later.
- **The fall-back** (F-h).
- **The load effect** (F-o, tier 2) and the **`$00`-before dependence** (F-n, tier 2) are about the data and the bus,
  not the address.
- So it ranks below theories 1 and 2. It stays because it is the largest bus-protocol difference T1 didn't
  reproduce.

**Its test: NT-B, a PHI2 delay into the rig's 74HC00** (section 8).
- The question is in the record: RAMRIG.md's *If T1 is clean*, "the address timing nearer the 65C02's" (line 403).
- The method is new. The firmware can't change the address sooner than one AVR clock (62.5 ns) after PHI2 falls, so
  the record's option can't reach 10–30 ns as written.

### Theory 4 (hypothesis): board-level coupling, or a ground shift, into one of the RAM's inputs

**The mechanism:**
- The rising data lines couple into an address or control track. Or the ground under the RAM moves against the 65C02's
  during the charging current.
- Either way, a low input looks high to the RAM for a few ns, and the chip starts a new access.
- This is H4, and the owner's address question asked at the pin.

**What it explains:** the onset and the fall-back, if the chip latches as in theory 1.

**What it struggles with:**
- **The rig has more coupling than the ACE and is clean.** Between data lines it shows a quiet line at 0.7 V against
  0.3 V (section 1a, rig).
- **No common trace pair.** The boards share no input-beside-data run except A1 beside D2 or D3 (section 1d). And a
  coupled glitch arrives with the edge at 21–28 ns, the same in good and failing reads.
- **PHI2 shows no precursor** (section 1b, tier 1).
- **The KIM's layout check** (the owner's point 4): the KIM's runs are different pairs on much shorter tracks (A2–D0
  32 mm, A1–D3 19 mm, A6–D6 14 mm, against the ACE's A8–D2 19 mm, WB–D7 13 mm, RB–D5 11 mm). So a layout version of
  this theory would need a different coupling path on each board, and it is kept only as a low-ranked hypothesis.

**Its test (in the record): H1(b) and H4, or the address question's A1.**
- **The limit on the ACE:** with only 15 cm ground clips, a reading near 0.6 V at an input can't be trusted.
- **NT-A also splits it:** theory 4 predicts a fail behind the buffer, since the bus still switches beside the RAM's
  input tracks.

### Theory 5 (hypothesis): the supply level, H6

- **The mechanism:** the Alliance's margin shrinks with VCC. Its drive, and so its current, grows with VCC, or its
  internal timing does.
- **What it struggles with:** T1 ran at 4.97 V. On the ACE, 4.95 V failed on its second visit and 4.85 V failed on both
  (F-p, tier 2). So 4.97 V isn't a level the ACE has shown to be safe, and the supply level alone can't explain T1's
  clean.
- **Its test (in the record):** the owner's BRK run, 5.20 V from the ACE's brick, with its reading fixed by the owner.
  It is in progress and not read here.

---

## 5. Dropped, one line each

- **The read hold** (the bus charge after the RAM lets go): every probed miss is R1, driven wrong before PHI2 falls
  (tier 1).
- **PHI2's layout on the ACE:** the KIM has no data line beside PHI2 and fails (SCOPE.md line 435). Also, PHI2 at U1
  pin 37 shows no disturbance before any miss (section 1b, tier 1).
- **The 74HC00's lot, or the 74HCT00 as a cure:** L6 failed with the HCT (tier 1). The lot claim is ruled out in the
  record.
- **Another driver on the bus** (the ARMSID, the PICO9918 PRO's 74HC245, the ROM):
  - the wrong level is a full 5.2 V, held for about 210 ns, with both pins agreeing (tier 1);
  - 0X fails without them (tier 2);
  - the KIM has none of them (tier 3).
- **Minority-carrier injection from the RAM's own overshoot or undershoot:** the rig's overshoot is the same and its
  undershoot more than twice as deep (section 1a, rig), yet T1 is clean. The ground-clip caveat applies, but the
  injection would have to be smaller on the rig, and the measurement points the other way.
- **`/CE` low across the address change as the cause (H3, alone):** the rig reproduces it exactly, A15 low across
  `$003B` to `$003C`, and is clean (rig). If H3 matters, it needs something else as well.
- **The CPU:** the second W65C02S fails (L8, tier 1).
- **Time of day, warmth, handling, power cycling, probes:** excluded by the owner's rules, and not used here.

---

## 6. H1–H8 against T1

| | Hypothesis (RAM-DATASHEETS.md) | T1 | Why |
|---|---|---|---|
| H1 | The output is updated more than once; a miss is a last update left wrong | **Leaves alone** | T1's captures are references on page `$FE`. They never fall back on the ACE either (tier 1), so they can't speak to it |
| H2 | The Alliance's own fast edges, several rising together, disturb a bit | **Sharpens.** It weakens the edge-rate form and leaves the current form | On the rig the same chip's edges are faster (4.7 against 7.2 ns) and it's clean. So edge speed alone isn't it. A smaller load means less charge and less current through the supply pins, which fits H2 read as current (theories 1 and 2) |
| H3 | The address changes while `/CE` is low | **Weakens** (as enough on its own) | The rig reproduces it exactly and is clean |
| H4 | A low input rises past the Alliance's 0.6 V while the outputs switch | **Weakens** | The rig couples more between lines (a quiet line at 0.7 against 0.3 V) and is clean. Inputs weren't probed, and the clips exaggerate |
| H5 | It is set off by the RAM's own outputs switching, not by PHI2's edge | **Splits it.** "Switching into any load" weakens; "switching into the machine's bus" stays | T1 has the same `$00`-to-page switching and is clean. Section 1b adds tier 1 support for "not PHI2's edge": nothing on PHI2 at the CPU's pin comes before a miss |
| H6 | The Alliance at VCC near its maximum | **Weakens** as T1's explanation | 4.97 V lies inside the ACE's failing range (tier 2). BRK will read it at 5.20 V |
| H7 | The ACE's heavier data-line load matters | **Strengthens** (still not shown) | It is the largest measured difference between the rig and the ACE (section 1a), and tier 2's load effect points the same way |
| H8 | The fall-back depends on the page, not on when the capture was taken | **Leaves alone** | T1 had no misses. Section 1c adds that L4's references 20–46 s from misses don't fall back, so a state lasting tens of seconds doesn't explain the references |

---

## 7. What each test is: new or in the record

| Test | Status | Source |
|---|---|---|
| **NT-A:** the Alliance behind a buffered interposer, on the ACE | **New** | — |
| **NT-B:** a PHI2 delay into the rig's 74HC00, putting the address change 5–25 ns after `RB` rises | **The record's question, by a new method** | RAMRIG.md line 403 |
| **NT-C:** the boards' decoupling layout copied onto the rig | **New as a test**; its lever is H2(c)'s, in the other direction (making the rig worse, not the ACE better) | RAM-DATASHEETS.md line 409 |
| The rig loaded to the ACE's measured edge | **In the record** (H7, RAMRIG's "heavier data bus"). New only in its target: add capacitance until the 2625's 1 V-to-3 V time at pin 17 reads about 7.2 ns, in place of an LCR meter | RAM-DATASHEETS.md line 414; RAMRIG.md line 406 |
| `$3B` = `$FF` on the rig | In the record (H2(b)) | line 409 |
| The supply current, still against toggling (C2) | In the record | lines 420–424 |
| The one-wire fix on the rig, the wrong bit's onset (H5) | In the record | line 412; RAMRIG *Later* |
| Page against time for the fall-back (H8) | In the record | line 415 |
| BRK, the rig on the brick | In the record; running | RAMRIG *Rulings* |
| A1, A2 and A2b (the address question) | In the record | RAMRIG.md lines 352–386 |
| Series resistors in D0–D7 (33 Ω or 100 Ω) | In the record (P11's interposer idea; H2(a)) | P11-RESULTS.md line 47 |
| Another production SRAM | In the record (recommendation test 5) | RECOMMENDATIONS.md §7 |

---

## 8. The new tests

### NT-A (new): the Alliance behind a buffer, on the ACE

**What it changes.** Only the load on the RAM's data pins.
- **The interposer:** a small board in U7's socket that carries the 2625 in its own socket. Every pin passes straight
  through, except D0–D7.
- **The buffer:** D0–D7 go to the A side of a 74HCT245. Its B side goes to the ACE's U7 socket.
- **So:** the RAM's data pins drive about 4 pF and a few millimetres, like the rig's. The 245 drives the ACE's bus.
- **The 245's controls:**
  - **DIR = `RWB`:** A to B on reads, B to A on writes.
  - **`/OE` = NAND(NOT A15, PHI2):** it is on only while PHI2 is high and the RAM is selected.
    - On reads, it drives the bus during PHI2-high, as the RAM does.
    - On writes, it passes the CPU's data to the RAM, and holds it past `WB`'s rise by its own turn-off delay.
    - It is off whenever PHI2 is low, so it never turns around while enabled.
- **Unchanged:** the RAM's `/OE`, `/WE` and `/CE`. They come from U14 and A15 as built.
- **Timing:** the buffer adds about 15–25 ns to the read data, against at least 170 ns of margin (RAM-DATASHEETS.md
  section 3).
- **An earlier ruling.** The owner once ruled out moving U7 to a breadboard, because jumper wires change the ns margins
  under test. Here the change in load is the thing under test, and the timing margins it touches are large.

**What each theory predicts:**

| With the RAM behind the buffer | Theories |
|---|---|
| Clean | 1 and 2: the RAM no longer charges the bus, so its supply pins carry little current |
| Fails | 3 (the 65C02's address timing is unchanged), 4 (the bus still switches beside the RAM's input tracks) and 5 (VCC is unchanged) |

The interposer's extra socket makes the RAM's supply loop slightly worse. That makes a clean leg harder to get, not
easier.

**The legs and readings, fixed now.** SCOPEROM's ROM, watcher and probes, as in L4: CH3 on the RAM's pin 17, now on the
interposer.

| Leg | U7 | Length | Reading |
|---|---|---|---|
| A1 | the 2625 in U7 directly | 60 min or 20 misses | Expect a fail, as in L4. Clean: stop, the machine has changed |
| B | the 2625 on the interposer | 60 min | Clean: "not seen with the RAM's data pins isolated from the bus". Fail: the RAM fails behind the buffer |
| A2 | the 2625 directly again | 60 min or 20 misses | Expect a fail. Clean: B can't be read |

- **B clean, with A1 and A2 failing:** the RAM's own drive into the ACE's bus is needed. Theories 1 and 2 are
  supported, and 3, 4 and 5 aren't needed. NT-C then tells 1 from 2.
- **B fails:** the load on the RAM's data pins isn't needed on the ACE. Theories 1 and 2 drop. The rig's remaining
  difference is the machine itself (its timing, its ground, its supply), so NT-B comes next.
- **A check on the interposer:** CH3's 1 V-to-3 V rise in B should come out near the rig's 4.7 ns.

**What it needs:**
- **Parts:**
  - a 74HCT245 (the owner has 74HCT245s, `archive/kicad/SD-FIRMWARE.md` line 45);
  - one spare 74HC00 or the 74HCT00 `18ANHYM G4`, for NOT A15 and the NAND;
  - a DIP-28 socket and a DIP-28 header (machined-pin strips);
  - perfboard and 100 nF;
  - two test-clip leads, for PHI2 and `RWB` from U14 pins 10 and 9.
- **U14 back in the ACE.** The `54AG5VM G4` is on the rig; it returns to U14 for this.
- **No firmware change and no EEPROM.**
- **Time:** about 1–2 hours to build, and 2–3 hours of bench. The 2625 failed 23 s into L4, so the A legs should end
  early.

### NT-B (the record's question, by a new method): the 65C02's address timing on the rig

**What it changes.**
- **The delay:** PHI2 from the Mega's PB0 reaches the rig's 74HC00 (pins 10 and 12) through a chain of an even number
  of inverting gates.
- **The target:** delay the 74HC00's view of PHI2 by about 35–50 ns. Then `RB` rises 5–25 ns before A0–A7 change, as on
  the ACE. A0–A7 change 62.5 ns after PB0's fall, so the delay should be 33–53 ns. The delay is measured on the scope
  before the run.
- **The firmware is unchanged.**

**Checks done on paper:**
- **The sample:** the Mega still samples 94 ns after PB0 rises. That is about 40 ns after the delayed `/OE` turns the
  outputs on. On the ACE the wrong bit is in place 12–17 ns after turn-on, so a held wrong bit would still be counted.
  An onset later than that on the rig would be missed: that's the test's blind spot.
- **Contention:** the Mega's drive windows are unchanged. `RB` and `WB` move about 45 ns later. A RAM read's `/OE` now
  ends about 50 ns after PB0 falls, and the Mega never drives a cycle before clock 5. So no new overlap appears.
  `rigcheck.py` doesn't model the delay; this hand check stands in for it.
- **Writes:** the Mega's data is held until 187.5 ns after PB0 falls, and `WB` rises about 50 ns after it.

**The legs and readings, fixed now.**
- **A:** T1, already clean.
- **B:** the delay, 60 min.
- **If B fails:** A again (expect clean), then B again (expect a fail).
- **B fails and the return is clean:** the 65C02's address timing is needed on the rig. Theory 3 is supported, and
  theories 1 and 2 would then need it too.
- **B clean:** "not seen with the 65C02's timing". Theory 3 is weakened as the reason for T1's clean.

**What it needs:**
- **Gates:** six inverting stages, about 6–8 ns each on a breadboard. They can come from a spare 74HC00 or the 74HCT00,
  plus the rig 74HC00's free gate A (pins 1–3, now tied to GND), or a 74HC04 if one is on hand. The count is adjusted
  to the measured delay.
- **A probe moved once:** to PB0 (D53), to measure the delay.
- **Time:** about 2 hours with the run. It uses the rig as it stands, with the 2625 and the borrowed U14.

### NT-C (new as a test; its lever is H2(c)'s): the boards' decoupling layout on the rig

**What it changes.**
- **First:** the owner records where the rig's RAM capacitor sits now. It is unrecorded.
- **Then:** the 100 nF is moved to match the boards. Its VCC lead stays within about 4 mm of pin 28. Its GND lead
  returns to pin 14 through about 40 mm of wire, as C16 and C3 do through the pour (section 1d).

**The legs and readings, fixed now.** A is T1; B is the moved capacitor, 60 min; B then A, as in NT-B.
- **B fails and the return is clean:** a RAM supply loop like this is enough to make the rig fail. Theory 2 is
  supported over theory 1.
- **B clean:** "not seen with the boards' loop". Theory 2 is weakened.

**The caveat, fixed now.** 40 mm of wire has several times the inductance of 40 mm of pour. So a fail reads as "a loop
this poor makes it fail", not "the boards' loop does".

**What it needs:** no parts. About 15 minutes, and a 60-minute run.

### Tests in the record still worth running after NT-A

- **H7 on the rig**, with the new target: add NP0 capacitors at the RAM's data pins until the 2625's 1 V-to-3 V rise
  at pin 17 reads about 7.2 ns. It separates theory 1 from theory 2 on the rig.
- **H2(b)** (`$3B` = `$FF`) once the rig fails. It tests whether the switching from `$00` is needed.
- **C2**, the supply current with the address still and then toggling. It is a measurement, not a cause test, and
  takes 15 minutes with a meter in series with pin 28. It shows whether the chip idles between accesses, which is the
  internal route theory 1 assumes.
- **H8**, once the rig fails. It tells page from time for the fall-back.

---

## 9. Verdict

**Is there a test worth running?** Yes, one: **NT-A, the Alliance behind a buffered interposer, on the ACE.**
- **It is new.**
- **It runs where the fault shows within minutes.**
- **It changes one thing:** the load on the RAM's data pins.
- **It uses parts on hand.**
- **Either result moves the question:**
  - **Clean between two failing legs:** the Alliance's own drive into the machine's bus is needed. Theories 1 and 2
    stand, and 3, 4 and 5 drop out as needed causes.
  - **A fail:** the load theories drop, and the rig's remaining difference is the machine itself. NT-B then tests the
    one bus-protocol difference left.
- **What it costs:** about a day: an interposer to build, U14 back in the ACE, and a three-leg sitting.

**What it won't do:**
- **It won't change the product decision.** The design has moved to the Hitachi on a 74HC00, and nothing here argues
  against that.
- **What it would settle:** whether the Alliance's fault belongs to the chip with the machine's bus, or to the
  machine's timing. That decides whether a buffered or lightly loaded Alliance could ever be a fallback part.

**If the owner wants no work on the ACE:** NT-B on the rig is the next best new test. It is cheaper but less likely to
fail, because theory 3 ranks lower.

**Where I'm unsure:**
- **The internal route:** whether the Alliance re-evaluates its read path at all after `/OE` falls. It is assumed by
  theories 1 and 2, and no sheet describes it. C2 is the cheapest look at it.
- **The `$BF` read:** why it never falls back, with seven lines rising. Theory 1 has no answer yet beyond "something
  address- or data-specific adds to the switching".

---

## Method and sources

- **The record:**
  - `buildup/RAM-DATASHEETS.md`, `RAMRIG.md`, `SCOPEROM.md`, `GATESIM.md`, `BUILDUP.md`, `STEPS.md`, `RAMSOAK.md`;
  - `scope/SCOPE.md`;
  - `archive/p11/P11-RESULTS.md`, `STABILITY.md`, `CART-READS-2026-11-21.md`;
  - `archive/shared-lines-audit/AUDIT.md`, which covers the interrupt and reset lines only, not the data bus;
  - `buildup/logs/reviews/recommend-2026-11-27/RECOMMENDATIONS.md`;
  - the bench notes of SCOPEROM L1–L8 and RAMRIG BC, T1, BRK and the wiring;
  - the memories listed in the brief.
- **The captures:** every reference and miss capture of SCOPEROM L1, L2, L4, L4b, L6 and L8, and of RAMRIG T1 and BC.
  They were decoded with `watch.py`'s `volts()` and its crossing method, interpolated between 4 ns samples, read in
  memory, with nothing written. BRK's captures were opened but are not used as a result.
- **The boards:** read with pcbnew (KiCad 3.9 Python, `LoadBoard` only):
  - `6502-ACE/Hardware/ACE Board/Rev 1.0/ACE Board.kicad_pcb`;
  - `6502-VCS/Hardware/Main Board/Rev 1.0/Main Board.kicad_pcb`;
  - `6502-COB/Hardware/Backplane Helper/Rev 1.0` and `Serial Card/Rev 1.0`.
- **What was measured:** each net's pads, track lengths and vias; same-layer parallel runs with a gap of 0.6 mm or
  less; the decoupling pad distances.
- **The datasheet text:** `buildup/logs/reviews/ratings-2026-11-26/txt/`, for the W65C02S, AS6C62256, AT28C256,
  DS1511, SST39SF040 and the CF spec Rev 2.0.
- **The web:** Alliance Memory PCN 20210125/SM, from Digi-Key's mirror, read in memory. Searches on the AS6C62256 and
  on false address-transition detection found no direct report of this fault. Patents describe noise on an address
  line making address-transition detection start a read wrongly, which supports theory 1's mechanism in general terms
  only.
