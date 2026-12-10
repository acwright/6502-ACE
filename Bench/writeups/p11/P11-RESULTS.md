> **Moved 2026-11-28.** P11's record is now in AC6502-ACE `Bench/`: its sessions in `LOG.md` (2026-11-09 to 2026-11-12), their logs in `logs/2026-11-09-cart-reads/` to `logs/2026-11-11-1mhz/`, and what they found in `2MHZ.md`; the KIM's 2 MHz session is in AC6502-KIM `Bench/`. The programs and runners are `Tools/bench/` in every repository.

# P11 results: can the machines run at 2 MHz? (closed 2026-11-11)

`PLAN.md` P11 opened on 2026-11-04 and was worked at the bench from 2026-11-09 to 2026-11-11. The evidence is in
[`STABILITY.md`](STABILITY.md) (results table and handoff) and [`CART-READS.md`](CART-READS.md); the logs are in
`cart-reads/logs/`. The owner's own summary, which this file follows, is [`P11.md`](P11.md).

**Read counts, corrected 2026-11-23:** one `romreads` run is 2,048 passes × 64 pages × 256 bytes × 2 reads, about
67 million reads (`romreads.asm`). So the ACE's "0 in about 67 million reads" at 1 MHz was two runs, about 134 million,
and each "about 200 million" six-run soak (12,288 passes) was about 400 million. The counts below are left as written.

## The ruling (owner, 2026-11-11)

**1 MHz stays the family's default and standard.** Every board is still drawn, labelled and tested for a 1 MHz clock.
2 MHz is possible, and the ACE shows it: the owner's ACE runs at 2 MHz with a 74HCT00 in U14. New revisions of the
ACE carry 2 MHz again as a jumper option (PHI2 SELECT, Rev 1.0's J1), with the guidance below. P11 is closed with what it has; the scope
work and the 1 MHz margin measurement were dropped on purpose (see *Not done*).

## Machine by machine

| Machine | 2 MHz? | What it rests on |
|---|---|---|
| **ACE** (Rev 1.0, RAM Patch 1.1, the owner's) | **Yes, with a 74HCT00 in U14 or a Hitachi RAM in U7** | With an Alliance AS6C62256 (2303) in U7 and the original 74HC00 in U14 it fails, about 100 to 1,000 bad reads per `romreads` run. With the 74HCT00 in U14 and the same RAM: an hour's soak, about 200 million pointer reads and 66 million bytes written and read back, all correct. With the Hitachi HM62256LP-70 and the original U14: 0 in every run (about 200 million reads in one soak). |
| **KIM** (today's KIM: VCS Main Board, Backplane Helper, COB Serial Card) | **Not cleared: the builder's risk** | Fails at 2 MHz with its own Alliance RAM (2 to 54 a run, D2) and with the ACE's (D4); 0, 0 with the Hitachi. Its `RB`/`WB` gate is U5 on the VCS Main Board, surface-mounted, so a 74HCT00 there was never tried. The KIM Board 1.0 has never run at 2 MHz. |
| **COB** | **Not tested** | Unchanged: a faster can is an option at the builder's risk, and serial is tested at 1 MHz. |

## The 2 MHz fault

At 2 MHz, with no cart, both machines sometimes read one bit of the pointer byte that `lda (zp),y` fetches from RAM
as 1 when it should be 0: D5 on the ACE, D2 on the KIM. It needs two parts together: a fast RAM (the Alliance
AS6C62256 parts) and a 74HC00 lot in the `RB`/`WB` gate that lets the RAM go early after `PHI2` falls (TI
`63ANVHK E4`). Change either one and it stops: another 74HC00 lot (TI `54AG5VM G4`), a 74HCT00 (TI `18ANHYM G4`) or
the Hitachi RAM each gave 0.

**The reading, unproven:** the RAM stops driving the data bus too soon for the CPU's 10 ns data hold after `PHI2`
falls. That hold time rests on the gate's propagation delay, and datasheets give only a maximum delay, never a
minimum, in any logic family. The 74HCT00 helps because its TTL input threshold (about 1.4 V, against the 74HC's
2.5 V) makes it switch later on `PHI2`'s falling edge. **What doesn't fit:** a hold margin should be the same at
1 MHz, where the ACE gave 0 in about 67 million reads. The scope that would have settled it wasn't used, so **the
fix was found by testing, not explained.**

## Guidance for builders (2 MHz, at the builder's risk)

Each fix is labelled with how far it has been proven:
- **A 74HCT00 for the RAM's `RB`/`WB` gate:** soaked for an hour, reads and writes, on one ACE, with one lot. The
  cheapest fix, and harmless at 1 MHz.
- **A Hitachi HM62256LP-70 (or another slower RAM):** clean in every run on both machines.
- **33 Ω series resistors in D0–D7 (an interposer under the RAM):** never built or tested. An idea, not a fix.
- **The R6551AP** is clean at 2 MHz: 12.6 million register reads, all correct. It's rated for 2 MHz, with no margin.
- **The R65C51P2 needs the WDC crystal circuit, and works with it.** In the ACE's own socket it gives no serial at
  any speed (three chips, two suppliers), because Y1 is a bare crystal. On 2026-11-11 a COB Serial Card at IO5 (the
  ACE's IO5 disabled), with an R65C51P2 and JP2 and JP3 closed (1 MΩ across XTLI–XTLO, 22 pF from XTLI to ground),
  ran clean: 6.3 million register reads and 100 XMODEM loads, 0 errors. So new revisions of the ACE and the KIM Board
  take the same two jumpered parts (owner, 2026-11-11), open by default; the BOM stays on the R6551AP.

## The other 2 MHz findings

- **SID, explained.** On the ACE Rev 1.0 the ARMSID is clocked from U5's fixed 1 MHz tap whatever J1 says, so at
  2 MHz half its accesses miss. The fix is to clock it from the CPU's `PHI2`. The ACE Rev 1.1 does that, and must
  keep doing it when J1 returns. Not tested on the bench: on a real 6581 the pitch follows `PHI2`, so music would
  play an octave high at 2 MHz; how the ARMSID behaves there is unchecked. **Checked 2026-11-21 (owner):** on the
  owner's Rev 1.0 with change 8 at 2 MHz, the BIOS finds the ARMSID and `SOUND` plays an octave up
  (`archive/plan/R1-P12-P16-2026-11-23.md`; AC6502-ACE `BOM.md` build notes).
- **CompactFlash, explained: BIOS work.** The BIOS probe's timeout is counted in cycles, so it halves at 2 MHz and
  the card is missed at boot (`archive/bios-plan/BIOS-PLAN.md` B4); `cfinit` brings it up afterwards. The bit errors seen on 2026-11-10
  came from the USB card reader (pin 50 bent into pin 49's hole), not the ACE. **Bench check after the B4 release:** a
  CF read and write round trip at 2 MHz, which has never been done.
- **Serial under BIOS 1.6, closed as not reproduced.** Phase 14 saw BASIC re-run old input and garbled boot text at
  2 MHz under BIOS 1.6. On 2026-11-10, 100 XMODEM loads and RUNs at 2 MHz under BIOS 1.6 gave 0 replays and 0 errors,
  which meets P11's test (100 loads). The cause is unknown. It ran while the failing RAM and U14 pair was fitted, so it
  isn't explained by that fault either. Reopen if it's seen again.
- **The keyboard settle delay (`archive/bios-plan/BIOS-PLAN.md` B5).** With 2 MHz an option again, `KB_SETTLE_COUNT` goes to **50**,
  not 40: 125 µs at 2 MHz against the encoders' 100 µs, and 250 µs at 1 MHz (owner, 2026-11-11).

## The Flash Cart's `$FF` reads: explained 2026-11-21

**Answered at the bench, 2026-11-21 ([`CART-READS-2026-11-21.md`](CART-READS-2026-11-21.md)):** the failures need the
Alliance AS6C62256 in U7, a CF card (any: a Promaster and a SanDisk both) and the 1 MB cart together. The Hitachi
HM62256LP-70 in U7 reads the 1 MB cart cleanly with a CF card in (A/B/A); with no CF card the Alliance does too; and
100 pF on D5 at J18 changed nothing. The cart is cleared, and the JLCPCB 1 MB cart is no longer needed to tell build
from design. The fix belongs to the ACE: `PLAN.md` P18. What follows is the record before it.

The cart failures that started P11's bench work (2026-11-09) look like the 2 MHz fault: D5 of the pointer byte read
as 1 (`$CF` as `$EF`, `$D7` as `$F7`). **The 74HCT00 doesn't cure them.** On 2026-11-11 at 1 MHz, with the 74HCT00 in
U14, the hand-built 1 MB cart gave 1,134 to 2,302 failures in each of 16 runs, the same as before. The 512 KB cart in
the same ACE straight after gave 0 in 8 runs. So the fault needs the 1 MB cart. What it disturbs is a read from the
ACE's RAM, a cycle in which the cart isn't selected. Either the build (the owner's suspect: flux residue, especially
around the TSOP chips U1 and U2) or the 1 MB design.

- **The ultrasonic clean, 2026-11-11: no change.** After flux remover and an IPA bath ([`CART-CLEAN.md`](CART-CLEAN.md)),
  the same 8-run retest gave 1,016 rising to 2,505, against 1,134 rising to 2,216 before, with the same signature and
  warm-up climb. So it isn't flux residue.
- **Then:** the JLCPCB-assembled 1 MB cart. If a factory-built cart fails the same way in this ACE, the 1 MB design
  is at fault; if it's clean, this build is. Until then the Flash Carts stay out of the stability work.

## What goes into the boards (`KICAD.md` step 4c)

**Done 2026-11-11:** all of the below is drawn, routed where needed, and pushed, and the DOCS describe it (AC6502-DOCS
`ae2acd2`, ACCURACY A80). Commits are listed in `KICAD.md` step 4c.

**Where the RAM is involved (owner, 2026-11-11).** A board whose 74HC00 makes `RB` and `WB` from `PHI2` and `RWB` for
a RAM takes a 74HCT00 there in its **new** revision; made revisions stay on the 74HC00. A netlist search of all five
repos (2026-11-11) found that gate on six boards. Four take the change now; their newest revisions (1.1) are drawn and never made, so
each takes it in place:

| Board | Gate | Its `RB`/`WB` also drive |
|---|---|---|
| ACE Board 1.1 | U14 | the RAM, the ROM, the banked RAM (AS6C4008), the RTC (DS1511Y), the CompactFlash socket |
| KIM Board 1.1 | U5 | the RAM, the ROM |
| VCS Main Board 1.1 | U5 (surface-mounted) | the RAM, the ROM |
| COB Memory Card 1.1 | U5 | the RAM, the ROM |

**The rest of the ACE's `WB` loads, tested 2026-11-11 at 1 MHz** with the 74HCT00 in U14 and every I/O select
connected (SW69-6 closed). The hour's soak had covered the main RAM only, and a later-ending `WB` leaves each part
less data hold after its write. All clean: the banked RAM (AC6502-ACE `Tests/check-ram.mjs`, 3 runs over every byte of
all 256 banks of both windows, 0 failures), the RTC's NVRAM (49,152 writes, 0 wrong) and the CompactFlash card (512 KB
written and read back through the BIOS, 0 wrong). Not repeated at 2 MHz: the hold is measured in nanoseconds after
`PHI2` falls, the same at either clock.

**Skipped for now:** the **COB RAM Card** (U6, its banked AS6C4008), because a new design of that card is already
planned and may make the change irrelevant (owner, 2026-11-11). The **COB Storage Card** (U1, which strobes only its CompactFlash socket), keeps its 74HC00: no RAM is
involved, and nothing showed that it needs the change (owner: "those other boards may or may not want that fix").

The **ACE Board 1.1** also takes:
- **The PHI2 SELECT jumper back as J1**, as on Rev 1.0, set to 1 MHz by default. U5's 1 MHz and 2 MHz taps go to it,
  and its middle pin is `PHI2` for the 65C02, the VIA, the ACIA, the SID and both slots: the SID stays on the CPU's
  clock. Rewrite the `REVISIONS.md` line that says Rev 1.1 runs at 1 MHz only, and the clock check in
  `Tests/check-schematics.mjs`.
- **Rev 1.0's designators back (owner, 2026-11-11).** Rev 1.1 was re-annotated (`REVISIONS.md`: `J2`–`J13` became
  `J1`–`J12`, with the diodes, resistors, capacitors and switches shifted too). It is re-annotated back, so every part
  keeps its Rev 1.0 number; only parts new in Rev 1.1 take new numbers, and a removed part's number stays unused.

**The ACIA's crystal circuit (owner, 2026-11-11).** The ACE Board 1.1 and the KIM Board 1.1 add the Serial Card's
optional crystal parts beside Y1: a 1 MΩ resistor across XTLI–XTLO through a solder jumper, and 22 pF from XTLI to
ground through another, both open by default (the R6551AP needs neither), closed for a WDC W65C51 or a Rockwell
R65C51P1/P2. The COB Serial Card and Serial Card Pro already have them; on both revisions their note now reads "Close JP2 & JP3
for WDC W65C51 or Rockwell R65C51P1/P2", and the README's jumper advice says the same (AC6502-COB `01c4a009`, done
2026-11-11).

The KIM Board stays 1 MHz only: a 2 MHz can there is the builder's risk. The common parts table in `PLAN.md` notes the
one 74HCT00.

**A future revision, not now:** drive the RAM's `/OE` from `RWB` alone instead of qualifying it with `PHI2`, with
`/WE` still gated by `PHI2` and `/CE` from the address decode. The RAM then holds the data until the address
changes, so the hold time comes from guaranteed minimums instead of a gate's luck. The owner rates it **medium risk**:
the RAM would drive the bus during `PHI2` low, so a glitchy select (as U19's was) could briefly turn on a second device
against it. It needs a netlist check and the `romreads`/`ramwrites` soak at both speeds.

## Beyond the boards

- **DOCS:** they describe the newest revision, so once the ACE Board 1.1 has its PHI2 SELECT jumper back, the DOCS say so, with the
  guidance above.
- **AC6502-EMULATOR and the KIMULATOR:** 2 MHz comes back as a Setting with a note, and on the command line, but not on the control bar (owner, 2026-11-11, reversing "1 MHz only for now" from earlier that day). `PLAN.md` P12.
- **The next BIOS** is no longer waiting for P11: `archive/bios-plan/BIOS-PLAN.md` B1–B5 and the one release (BIOS 1.7 on `v1.x`, the
  next 2.x on `main`).

## Not done, on purpose (owner, 2026-11-11)

- **No scope or meter work:** the hold time at `PHI2`'s fall was never measured, so the mechanism stays a reading.
- **No more chip swaps:** the other Alliance chips with the original U14 (does every Alliance part fail with it?) were
  not tried, and no A/B/A with the original U14 was run for the cart.
- **The 1 MHz margin** (supply, clock and heat sweeps, an overnight `busmargin`) was not measured. 1 MHz rests on the
  family's record and the ACE's 0 in about 67 million reads. An overnight `busmargin` at 1 MHz needs no hands and can
  still be run.
- **The KIM and the COB at 2 MHz** (`PLAN.md` P11 step 3) were not run beyond the KIM's `romreads` above.
