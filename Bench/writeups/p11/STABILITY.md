> **Moved 2026-11-28.** STABILITY's record is now in AC6502-ACE `Bench/`: its sessions in `LOG.md` (2026-11-10 and 2026-11-11), their logs in `logs/2026-11-10-2mhz/` and `logs/2026-11-11-1mhz/`, and what they found in `2MHZ.md`; the KIM's runs are in AC6502-KIM `Bench/` (`logs/2026-11-10-2mhz/`). The programs and runners are `Tools/bench/` in every repository.

# STABILITY: are the computers solid, and what limits them? (`PLAN.md` P11)

Opened 2026-11-10, after `CART-READS.md` (digest: https://claude.ai/artifact/XqhFqG2WEN2u7hrk2uYdJB). **No cart is fitted
in any of this work** (owner, 2026-11-10): the Flash Carts are retired from testing until a JLCPCB-assembled one
exists, because the hand-built 1 MB cart's intermittent fault added unknowns.

**Read counts, corrected 2026-11-23:** one `romreads` run is 2,048 passes × 64 pages × 256 bytes × 2 reads, about
67 million reads (`romreads.asm`). So "0 in 67 million reads" at 1 MHz was two runs, about 134 million, and each
"about 200 million" six-run soak (12,288 passes) was about 400 million. The counts below are left as written.

**Closed 2026-11-11 with P11: [`P11-RESULTS.md`](P11-RESULTS.md).** 1 MHz stays the standard; the 74HCT00 in U14 is
the ACE's 2 MHz fix, found by testing; the scope step and the 1 MHz margin were dropped (owner). The handoff below is
kept as the record. The last bench work, on 2026-11-11, was the Flash Carts at 1 MHz with the 74HCT00 (the last two
rows of *Results*). **Bench state after it:** the ACE at 1 MHz (J1 on pins 1–2), the 2303 in U7, the 74HCT00 in U14,
SW69-6 open, the VGA unplugged, the 512 KB cart in J17. One test is still to come: the 1 MB cart after an ultrasonic
clean ([`CART-CLEAN.md`](CART-CLEAN.md)); its result goes in *Results* and in `P11-RESULTS.md`.

## Handoff (2026-11-10, about 19:15 local, after the soak): where to pick up. Tomorrow starts with the scope (step 2)

**Bench state.** The ACE (Rev 1.0, RAM Patch 1.1, BIOS 2.x, R6551AP): **J1 on 2 MHz**, SW69-6 (IO6) open, CTS EN and
DCD EN on ground, no cart, **the VGA unplugged** (power and the FTDI only). **U7: its own Alliance (2303). U14: the TI
SN74HCT00N (`18ANHYM G4`)**, which passed an hour's read-and-write soak at 2 MHz, 00:15–01:11 UTC: six `romreads`
and six `ramwrites`, all 0 (`cart-reads/logs/soak-ACE-HCT-2303.summary`). The ACE was left on. Out of the ACE: the original U14 (TI
SN74HC00N `63ANVHK E4`), the new 74HC00 (TI `54AG5VM G4`), the Hitachi HM62256LP-70 and the new Alliance AS6C62256
(never fitted; date code not yet recorded). The KIM (VCS Main Board, Backplane Helper, COB Serial Card, BIOS 1.6):
its own Alliance (2039), the 2 MHz can, last used 20:26 UTC. One serial cable (`/dev/cu.usbserial-FTDMBHZ7`) is
moved between them.

**Established on 2026-11-10.**
- **The 2 MHz fault needs two parts together: a RAM like the Alliance AS6C62256 and a U14 like the original
  74HC00.** Change either one and it goes. With the 2303 untouched in U7, the original U14 gave 108, 65 and then
  157, 110; the new 74HC00 lot gave 0, 0, and the 74HCT00 gave 0, 0. With the original U14, the Hitachi gave 0 in all
  ten runs on both machines, among them a 30-minute soak in the setup where the 2303 gave 787 (about 200 million
  pointer reads).
- **The fault is a 0 read as 1 at `PHI2`'s fall, when U14 lets the RAM go.** The 74HCT00's TTL thresholds make `RB`
  and `WB` end a few nanoseconds later after `PHI2` falls, and that cures it. So the RAM releases the bus too soon
  for the CPU's hold, with a fast-edged RAM and a fast U14 lot together crossing the line. One thing doesn't fit yet:
  a hold margin is the same at 1 MHz, where the ACE gave 0 in 67 million reads. A scope on `PHI2`, `RB` and a data
  line at `PHI2`'s fall would measure it.
- **With a failing pair, the rate wanders from 0 to about 1,000 per run** with power cycles, fittings and cables, so
  only A/B/A comparisons within minutes count. **Eliminated:** time of day and warmth (the same chip gave about 100
  and then about 1,000 within half an hour in the afternoon); the VGA's earth path (787, 550 out; 521, 460 in);
  the test program (every build the same 2,685 bytes); J1's shunt; the capture box. The ACE's ground floats at
  42 V AC to mains earth when the VGA is out (its 3-prong brick doesn't earth its output): plug cables in with the
  brick out of the wall.
- **Which line fails depends on the pair:** the ACE fails on D5 (`$DF`), the KIM on D2 (`$F3`) with its own RAM and
  on D4 (`$E5`) with the ACE's.
- **The R65C51P2 doesn't work in the ACE** (no serial either way), most likely because its oscillator won't start on
  Y1's bare crystal; the R6551AP works. Three R65C51P2s from two suppliers all fail the same way.
- `busmargin` and `ramwrites` work on hardware (`ramwrites` checked in the emulator with faked faults first).

**Next, in order.**
1. ✅ **The soak passed** (2026-11-11 00:15–01:11 UTC): with the failing 2303 in U7 and the 74HCT00 in U14, about
   200 million pointer reads and 66 million bytes written and read back, all correct, code sum unchanged. **The
   74HCT00 in U14 is the candidate fix for 2 MHz on the ACE, writes included.** It isn't yet the verdict: an hour on
   one board, and the cause is measured only by its effect.
2. **A scope**, if one is at hand: `PHI2`, `RB` and D5 at `PHI2`'s fall, with the original U14, the new 74HC00 and the
   74HCT00. The nanoseconds of hold each gives, and why 1 MHz is clean.
3. **The other Alliance chips with the original U14** (the KIM's 2039, then the new one): does every Alliance part
   fail with it? A/B/A against the 2303.
4. **The KIM**: its `RB`/`WB` gate is U5 on the VCS Main Board, surface-mounted, so not a swap. It fails with its own
   RAM and was clean with the Hitachi.
5. **The 1 MHz verdict**: still to be measured on both machines (P11 asks for the margin at 1 MHz).
6. Only if needed: the series-resistor interposer (33 Ω in D0–D7 between U7's socket and the RAM).
7. For `PLAN.md` P11: what new revisions should do, once 1–3 have answered (a 74HCT00 for `RB`/`WB`, or a design
   change to when `/OE` ends).

**Bench practice.** Every comparison is A/B/A within minutes: a baseline, the change, the baseline again, two runs
each, nothing else touched. A run is `node cart-reads/run.mjs <program> --label <state>`; the ACE (BIOS 2.x) must be
at the BASIC prompt, and it answers typed lines only on its screen (a typed line proves nothing over serial; the
XMODEM NAK does). The KIM's BIOS 1.6 splash takes a Return over serial. Never save to the CF card at 2 MHz until a
read-back has shown the CF path clean at that speed. Before writing a card on the Mac, confirm the disk by size with
`diskutil list external physical`; `dd` needs `sudo`, so the owner runs it. Verify every card write by reading it
back and comparing checksums. Soak a fix, not an unknown (owner, 2026-11-10).

**Also open, outside the bench.** The Flash Cart order (owner, 2026-11-10): the recommendation is the 1 MB build from
JLCPCB, because it runs 512 KB images too; AC6502-VCS `Production/Flash Cart/Rev 1.1/` holds only the 512 KB build
(U2 and C2 left out), so a 1 MB `bom.csv`/`positions.csv` must be generated and checked first, and LCSC C43083883
stock checked at order time (two per cart). A new USB CF reader is to be bought (the current one works with its pin
50 bent aside).

**The question.** At 1 MHz, the family standard, do the ACE and the KIM read and write reliably, and with how much
margin? At 2 MHz, which part of the design gives way, and what would fix it?

**What's known.** At 2 MHz, with no cart, both machines misread the pointer byte that `lda (zp),y` fetches from RAM:
one data line that should stay low while most of the others rise is latched high. It takes a fast RAM (the Alliance
parts) and a U14 lot that releases the RAM early together; a slower RAM (the Hitachi), a later-releasing U14 (the
74HCT00) or another 74HC00 lot each cure it. At 1 MHz the ACE gave 0 in about 67 million reads, cold and warm; the
KIM hasn't been measured at 1 MHz without a cart. The R6551 is clean at 2 MHz.

**The approach.** The 2 MHz fault is the instrument: with a failing pair it fails tens to hundreds of times in five
minutes, so a change that matters shows at once. The ACE's chips are all socketed (U7 in a dual-wipe socket), so part
swaps happen on the ACE; the KIM's RAM socket is round-pin and is left alone (owner, 2026-11-10).

## The tools

- **`romreads`** (exists, `cart-reads/romreads.asm`): 2,048 passes of `(zp),y` reads of ROM pages `$C0`–`$FF`, with
  the pointer's low byte at `$00`. About 5 minutes at 2 MHz, 10 at 1 MHz. Run from the BASIC prompt with
  `node cart-reads/run.mjs romreads --label ...`. BIOS 1.6's splash needs a Return first.
- **`busmargin`** (`cart-reads/busmargin.asm`, written and checked in AC6502-EMULATOR with a forced D5 fault; first run
  on hardware 2026-11-10, on the KIM, 7 minutes at 2 MHz): the same `(zp),y` read with the pointer at `$3B`/`$3C`, its low byte P swept `$00`–`$FF` and its
  high byte H over RAM `$40`–`$7F` (each page filled with its own number, so a misread names itself) and ROM `$C0`–`$FF`.
  256 passes, about 67 million reads, about 4 minutes at 2 MHz and 8 at 1 MHz. `node cart-reads/run.mjs busmargin
  --label ...`; for a BIOS 1.6 machine (the KIM) set `BIOS_IMAGE=cart-reads/build/bios-1.6.bin` so ROM pages decode.
  The summary gives failures by H, by P, by bit and direction, and the top P→H pairs.
- **`aciareads`** (`cart-reads/aciareads.asm`): R6551 register read-back, about 15 s. **`cfinit`**: brings up the CF card
  after a 2 MHz boot.
- **`ramwrites`** (`cart-reads/ramwrites.asm`, 2026-11-10, checked in AC6502-EMULATOR with a faked read fault and a
  faked stored fault): six patterns (`$00`, `$FF`, `$55`, `$AA`, page EOR offset and its complement) written over RAM
  `$1000`–`$7FFF` with `sta (zp),y` and read back with `lda (zp),y`; a wrong byte is read again, so the summary splits
  read faults from bytes stored wrong. After every pattern it sums its own code, because every write is followed by an
  opcode fetch from the program, in RAM: a write enable that ends late would corrupt the code. 64 passes, about
  4 minutes at 2 MHz. `node cart-reads/run.mjs ramwrites --label ...` (BIOS 2.x).
- **The soak:** a shell loop of `run.mjs` runs, each logged, with a one-line summary per run in a
  `logs/soak-*.summary` file (no separate runner needed). Soak a candidate fix, alternating `romreads` and
  `ramwrites`.
- **Card builds** (`--asm-define CONSOLE=1 CFSAVE=1`, in `cart-reads/build/cf/`): `ROMREADS.PRG` and `BUSMARG.PRG` print
  to the screen and save their memory to the card (`RRDUMP.BIN`, `BMDUMP.BIN`) before reporting; `dumpdecode.mjs`
  turns a dump back into the serial lines and summary. `STAB.BAS` is the same test in BASIC (`PEEK`). Card images:
  `cffs`. At 2 MHz, run `cfinit` over serial first (the BIOS misses the card at boot); never save at 2 MHz until a
  read-back has shown the CF path clean at that speed.

## The steps

*The notes below are the plan and leads as they stood during 2026-11-10. The evening's results (the RAM and U14 pair)
superseded the temperature and time-of-day leads, which were eliminated; the handoff above has the current plan.*

**The 2 MHz rate on the ACE has dropped since the morning, cause unknown (2026-11-10).** At 15:12 and 15:26 UTC it gave
1,275 and 1,027 per run. From 17:09, in the same configuration (no cart, BIOS 2.x, SW69-6 open), it gave 39, then 9.
The second run was the warmer, so this isn't simply warm-up. Between the two sets, the BIOS EEPROM was swapped out of
its ZIF socket and back, carts went in and out of J17, and the ACE ran at 1 MHz for about an hour. Until the rate is
steady, each swap is compared with runs made just before and after it, with the power off for under a minute.

**A lead: J1's jumper.** Between the morning's 1,275 and the afternoon's 5, the owner changed nothing but J1, which
was moved for every change of clock (to 2 MHz at 15:09, to 1 MHz about 15:50, to 2 MHz before 17:09). J1 carries
`PHI2` to the CPU, to U14 (`RB` and `WB`, so when the RAM lets go of the bus), and to the VIA, ACIA and both slots.
A shunt seated with some contact resistance would slow `PHI2`'s edges and shift the CPU's latch against the RAM's
release. Tested at 17:33: after a reseat, 1 failure in 1,024 passes, no change; the owner reports a firm fit. Not J1.

**The ACE's 74HC00s** (owner's photo, 2026-11-10), all socketed, all TI SN74HC00N from different lots: U11 `78W80XF E3`
and U16 `43A4C9M G4` (the ROM select), U14 `63ANVHK E4` (`RB`, `WB`). Spares: one 74HCT00; 74HC00s are on order with
the KIM parts.

**The next lead: temperature, with the board cooler giving more failures.** The owner's bench photo (about 17:40 UTC,
11:40 local) shows direct sun across the ACE. The morning's 1,275 and 1,027 were at 15:12 and 15:26 UTC (9:12 and 9:26
local), and this afternoon's runs fell as the ACE warmed: 39, 9, 5, 5, 1, 0. Shaded 17:45–18:00: 0, 0, 0, so not confirmed; the room had warmed
too. Next: a cold-morning repeat. The capture box was on all day, so it can't explain the change.

**Not a 2 MHz fault, and not the card: the USB CF reader loses D10 (2026-11-10).** At 2 MHz the BIOS's CF probe
times out at boot (`archive/bios-plan/BIOS-PLAN.md` B4); `cfinit.asm`, loaded over serial, brings the card up afterwards. `DIR` showed
every odd-offset byte with bit 2 read as 0 (`SPAB` for `STAB`, `RKMREADS`, `BQSIARG`, size 638 for 1,662), the same at
1 MHz. The Mac's read-back of the 12 sectors written gave sha1 `d10b1051…`: exactly the written bytes with bit 2 of
every odd byte cleared (338 bytes, nothing else). A SanDisk Ultra II 2 GB, written and read back through the same
reader, gave the same `d10b1051…`, and neither backup image has a single odd byte with bit 2 set (59 million non-zero
odd bytes in the Promaster's), so the reader drops D10 (CF pin 49) on reads and writes alike. The ACE uses 8-bit
mode, D0–D7 only, and read faithfully what the reader wrote. Both cards are probably fine; both backups are damaged
in the same way and must not be restored. To prove the cffs path: a different reader, or copy files to the card from
the ACE itself. **Found and patched the same day:** the reader's pin 50 (ground) was bent into pin 49's hole;
the owner bent it out of the way. The SanDisk then read back `9db626cf…`, exactly as written. A new reader is to be
bought.

**SW69 on the ACE:** position 6 (the VIA's select) has been open in every ACE run so far, including the 2 MHz
`romreads` runs of 15:12 and 15:26; the others are closed. It stays open through the RAM swaps, so they compare like
with like. Afterwards, two warm runs with SW69 all closed: the I/O selects shaped the cart failures, and the VIA
connected is the machine's normal configuration.

**The RAMs on hand** (owner's photos, 2026-11-10): the ACE's U7 is an Alliance AS6C62256-55PCN, date code 2303, lot
CU35010B0862G; the KIM's is an AS6C62256-55PCN, 2039, lot CT45002B05W1G (both socketed); a spare Hitachi
HM62256LP-70, date code 0432. The two Alliance chips are from different lots, made more than two years apart. Arrived
2026-11-10 with the KIM single-board order (Digi-Key): a new AS6C62256, never in either machine (date code and lot to
be recorded when fitted), and a 74HC00 for U14. On the KIM the order became: the ACE's 2303, the Hitachi, the new
Alliance, then the KIM's 2039 back as the closing baseline. The
order on the ACE, two warm runs each: the Hitachi; the KIM's Alliance (2039); the ACE's own (2303) back. Then the KIM
with the ACE's chip: if the weak line follows the chip (D5 moves to the KIM, D2 to the ACE), the RAM is the cause; if
each board keeps its own line, the boards are.

1. **Part swaps on the ACE at 2 MHz, measured with `romreads`.** No cart, BIOS 2.x, J1 on 2 MHz. Two baseline runs,
   then one swap at a time, two runs each, and a baseline again at the end, so warm-up isn't mistaken for an effect:
   - U7, the 62256 RAM: another of the same, then another maker's or a faster part;
   - U1, the W65C02S: a second one;
   - U14, the 74HC00 that makes `RB` and `WB`: a second 74HC00 (a 74AC00 only if one is at hand, noting it switches
     faster and rings more).
2. **The ACE's bus load at 2 MHz.** Pull its other bus parts one at a time, cumulatively (ARMSID, CF card and adapter,
   PICOVDP, RTC, banked RAM and latches, VIA), two `romreads` runs each. If the rate falls towards the KIM's, load
   sets it.
3. **The margin map**, with `busmargin`, at 2 MHz on both machines: which lines fail after which patterns.
4. **Margin at 1 MHz**, with what's at hand:
   - the supply: 4.75, 5.00 and 5.25 V from an adjustable bench supply;
   - the clock: the ACE's 16 MHz can swapped for 12, 20 or 24 MHz gives 0.75/1.5, 1.25/2.5 or 1.5/3 MHz on J1;
     the KIM takes a can of the frequency itself;
   - warmth: a hair dryer on the CPU, the RAM and the glue in turn, at 2 MHz.
5. **The 1 MHz soak:** `busmargin` overnight on each machine. The aim is billions of reads with 0 failures.
6. **The write-up:** whether 1 MHz has a safe margin, and what 2 MHz would need (a part, a design change, or nothing).

*Done when* each machine has a 1 MHz verdict with its margin measured, the 2 MHz fault has a named cause, and `PLAN.md`
P11 says what new revisions should do.

## Results

| Date, time (UTC) | Machine, state | MHz | Program | Failures | Log |
|---|---|---|---|---|---|
| 2026-11-09 | ACE, cold and after 20 min | 1 | `romreads` ×2 | 0, 0 | `cart-reads/logs/romreads-2026-11-10T03-36-46-cold_cf_in`, `…T03-46-32-warm_cf_in` |
| 2026-11-10 15:12 | ACE, every part fitted, BIOS 2.x, warm | 2 | `romreads` | 1,275 (`$DF`, D5) | `cart-reads/logs/romreads-2026-11-10T15-12-17-S0_2MHz_nocart_warm` |
| 2026-11-10 15:26 | ACE, the same, BIOS 1.6 | 2 | `romreads` | 1,027 (`$DF`, D5) | `cart-reads/logs/romreads-2026-11-10T15-26-22-bios16_2MHz_nocart` |
| 2026-11-10 16:18–16:38 | KIM, BIOS 1.6, cold to warm | 2 | `romreads` ×4 | 34, 53, 42, 54 (`$F3`/`$F1`, D2) | `cart-reads/logs/romreads-…KIM_2MHz_bios16_run1`–`4` |
| 2026-11-10 17:09–17:28 | ACE, every part fitted, BIOS 2.x, SW69-6 open, from power-on (J1 moved to 2 MHz just before) | 2 | `romreads` ×4 | **39, 9, 5, 5** (`$DF`, D5): falling as it warmed, about 250 times below the morning | `cart-reads/logs/romreads-…T17-09-11-STAB_ACE_2MHz_baseline1` to `…T17-23-58-…warm4` |
| 2026-11-10 17:33 | ACE, the same, after J1's shunt was pulled and refitted | 2 | `romreads`, 1,024 passes | 1 | `cart-reads/logs/romreads-2026-11-10T17-33-13-STAB_ACE_2MHz_J1_reseat1` |
| 2026-11-10 17:40 | ACE, the same, the VGA capture box (on all day, left of the ACE) switched off, its cable still in; the ACE in direct sun (owner's photo) | 2 | `romreads` | 0 | `cart-reads/logs/romreads-…STAB_ACE_2MHz_capture_off_cable_on` |
| 2026-11-10 17:45–18:00 | ACE, the same, shaded from the sun (owner: the morning was even more shaded), capture box off | 2 | `romreads` ×3 | 0, 0, 0 | `cart-reads/logs/romreads-…STAB_ACE_2MHz_shaded1`–`3` |
| 2026-11-10 18:27 | ACE at 2 MHz: the boot banner lacks CF and SID (as in Phase 14); `cfinit.asm`, loaded over serial, found the card ready and set `HW_CF` | 2 | `cfinit` | CF READY | `cart-reads/logs/cfinit-2026-11-10T18-27-34-ACE_2MHz` |
| 2026-11-10 18:29 | ACE at 2 MHz, **SW69-6 closed (VIA connected; the owner closed it to type)**, `DIR` of the card written from the Mac (cffs, disk 0) | 2 | BASIC `DIR` | **every wrong byte has D2 read as 0:** `SPAB.BAS` (`STAB`), `RKMREADS` (`ROMREADS`), `BQSIARG` (`BUSMARG`), size 638 for 1,662 (`$06`→`$02`) | owner, on the monitor; the same at 1 MHz: the USB reader had written it so (see below) |
| 2026-11-10 18:54 | ACE, BIOS 2.x, SW69-6 open, the SanDisk Ultra II 2 GB (first time in the ACE; CF found at boot). `DIR` clean; `LOAD "ROMREADS.PRG"` from the card, `RUN`; it saved `RRDUMP.BIN` (2,790 bytes) to the card, read on the Mac with cffs and `dumpdecode.mjs` | 1 | `romreads` (CF build) | **0** in 2,048 passes; screen `T 0000` agrees: **the cffs → card → ACE → card → Mac path works** | `cart-reads/logs/romreads-cf-2026-11-10T19-05-19-ACE_1MHz_sandisk_cf_roundtrip` |
| 2026-11-10 19:12–19:22 | KIM, BIOS 1.6, its own Alliance RAM (2039), no cart; step 1 baselines 1 and 2, from a few minutes after power-on | 2 | `romreads` ×2 | **16, 8** (`$F3`, D2; no `$F1`), against 34–54 at 16:18–16:38 (10:18 local): lower later in the day, as on the ACE | `cart-reads/logs/romreads-2026-11-10T19-12-33-KIM_2MHz_RAM2039_base1`, `…T19-17-34-…base2` |
| 2026-11-10 19:25–19:40 | ACE, BIOS 2.x, a **Rockwell R65C51P2 in place of the R6551AP** (the open question: does the CMOS part work there?). The BIOS reports serial found at boot, so the registers answer on the bus; the XMODEM `LOAD` gets **no NAK**, over a PL2303 cable or the FTDI, with CTS EN and DCD EN both on ground. Lines typed over the FTDI never reached the screen, with CTS EN on ground or the cable and with DCD EN moved | 1 | `aciareads` | **does not work: no serial in or out.** The control, the R6551AP refitted at 19:34 between the two FTDI tries, loaded and ran `aciareads` with 0 wrong reads. The likely cause, unproven: the CMOS part's oscillator doesn't start on Y1, the bare 1.8432 MHz crystal, with no 1 MΩ feedback resistor (a scope on the ACIA's RxC pin would show it). The owner agrees: three R65C51P2s from two suppliers have all failed this way, which is more likely the circuit than three bad chips | `cart-reads/logs/aciareads-2026-11-10T19-34-09-ACE_R6551AP_control_after_R65C51P2` (no log for the failed loads: they time out before saving) |
| 2026-11-10 19:41–19:51 | KIM, the same, with **the ACE's Alliance RAM (2303)** in its socket (power off about a minute) | 2 | `romreads` ×2 | **10, 0**: run 1 all `$E5` read as `$F5` (D4, 0→1, in the 5 records that name the bit), not the KIM's `$F3`/D2 nor the ACE's `$DF`/D5 | `cart-reads/logs/romreads-2026-11-10T19-41-38-KIM_2MHz_RAM2303_run1`, `…T19-46-35-…run2` |
| 2026-11-10 19:55–20:05 | KIM, the same, with **the Hitachi HM62256LP-70** | 2 | `romreads` ×2 | **0, 0**: can't separate the chip from the afternoon's falling rate (KIM 16, 8, 10, 0 since 19:12) | `cart-reads/logs/romreads-2026-11-10T19-55-13-KIM_2MHz_Hitachi_run1`, `…T20-00-06-…run2` |
| 2026-11-10 20:09–20:19 | KIM, the same, **its own Alliance (2039) back** (closing baseline) | 2 | `romreads` ×2 | **2, 6** (`$F3` ×7, `$F2` ×1): its own chip fails again after the Hitachi's 0, 0, so the afternoon's fall isn't a steady slide; the series by chip is 2039 16, 8; 2303 10, 0; Hitachi 0, 0; 2039 2, 6 | `cart-reads/logs/romreads-2026-11-10T20-09-16-KIM_2MHz_RAM2039_close1`, `…T20-14-09-…close2` |
| 2026-11-10 20:19–20:26 | KIM, the same (2039), **`busmargin`'s first hardware run** (`BIOS_IMAGE=build/bios-1.6.bin`); the tool works on hardware, 7 minutes at 2 MHz | 2 | `busmargin`, 256 passes | **2** in about 67 million reads: one decoded, P `$EC` → H `$53` read as `$73` (D5, 0→1, 3 lines rising), on a RAM page; one a wrong compare (P `$FD`, H `$43`) | `cart-reads/logs/busmargin-2026-11-10T20-19-03-KIM_2MHz_RAM2039_first_hw` |
| 2026-11-10 20:30–20:40 | ACE, BIOS 2.x, R6551AP, J1 on 2 MHz, SW69-6 (IO6) open, FTDI only, no cart, **its own Alliance (2303) refitted in U7** after its spell in the KIM; RAM-swap baseline (the swaps moved to the ACE's dual-wipe socket, owner's call) | 2 | `romreads` ×2 | **97, 102** (`$DF`, D5): back up from 0, 0, 0 at 17:45–18:00, in the afternoon, after the RAM, the ACIA and both serial jumpers had been out and back | `cart-reads/logs/romreads-2026-11-10T20-30-29-ACE_2MHz_RAM2303_base1`, `…T20-35-23-…base2` |
| 2026-11-10 20:51–21:01 | ACE, the same, **the Hitachi HM62256LP-70 in U7** (power off under a minute) | 2 | `romreads` ×2 | **0, 0**, against 97, 102 with the 2303 just before; the KIM also gave 0, 0 with the Hitachi between non-zero runs of its own chip | `cart-reads/logs/romreads-2026-11-10T20-51-20-ACE_2MHz_Hitachi_run1`, `…T20-56-14-…run2` |
| 2026-11-10 21:06–21:16 | ACE, the same, **the 2303 back in U7** (A/B/A) | 2 | `romreads` ×2 | **1,023, 1,010** (`$DF`, D5): the morning's rate, ten times the 97, 102 of the same chip in the same socket half an hour before. The chip sets whether it fails (Hitachi 0, 0 between); the rate of one chip changes with each fitting | `cart-reads/logs/romreads-2026-11-10T21-06-45-ACE_2MHz_RAM2303_again1`, `…T21-11-42-…again2` |
| 2026-11-10 21:27–21:30 | ACE, the 2303 **not reseated**, but after two failed loads (no NAK; the owner powered down and unplugged its cables to take it to the soldering bench, then plugged them all back as before). **Press test**: hands off to 21:28:15, a firm press on the 2303 to 21:29:00, then released | 2 | `romreads`, 1,024 passes (`--define PASSES=1024`) | **10** (`$DF`): per 128 passes 0, 0, 4, 0, 0, 0, 1, 5; no clear change while pressed. **The rate fell from about 1,000 per 2,048 passes to about 20 without the chip being touched**: only the power cycle and the cables, unplugged and replugged | `cart-reads/logs/romreads-2026-11-10T21-27-22-ACE_2MHz_RAM2303_presstest` |
| 2026-11-10 21:34–21:44 | ACE, the 2303 as before, **the VGA cable unplugged at the ACE** (power and FTDI only), from power-on. **42.0 V AC** measured from the ACE's GND to the loose VGA cable's shell (the monitor's earth) during run 1: the brick (3-prong, not defeated) leaves the ACE's ground floating; the VGA earths it | 2 | `romreads` ×2 | **787, 550** (`$DF`), against 10 in 1,024 passes just before with the VGA in. Per 128 passes, run 1: 124, 78, 62, 50, 55, 54, 31, 33, 31, 42, 43, 39, 28, 36, 42, 39; run 2 about 30 each | `cart-reads/logs/romreads-2026-11-10T21-34-07-ACE_2MHz_RAM2303_noVGA1`, `…T21-39-04-…noVGA2` |
| 2026-11-10 21:46–21:57 | ACE, the 2303 as before, **the VGA back in to the stand-alone monitor** (the brick out of the wall while plugging), from power-on | 2 | `romreads` ×2 | **521, 460** (`$DF`), against 787, 550 with the VGA out: at most a modest effect. **The VGA's earth path is not what sets the rate** (eliminated as the main factor) | `cart-reads/logs/romreads-2026-11-10T21-46-51-ACE_2MHz_RAM2303_VGAin1`, `…T21-51-48-…VGAin2` |
| 2026-11-10 22:01–22:31 | ACE, **the Hitachi HM62256LP-70 in U7, the VGA unplugged** (the setup that gave 787, 550 with the 2303), from power-on: **soaking the candidate fix** | 2 | `romreads` ×6 | **0, 0, 0, 0, 0, 0**: 12,288 passes, about 200 million `(zp),y` pointer reads, none wrong. With the KIM's 0, 0 and the ACE's earlier 0, 0, the Hitachi has never failed | `cart-reads/logs/romreads-2026-11-10T22-01-18-ACE_2MHz_Hitachi_noVGA_soak1` to `…T22-25-43-…soak6` |
| 2026-11-10 22:32–22:42 | ACE, **the 2303 back in U7**, VGA out, **U14 the original TI SN74HC00N (`63ANVHK E4`)**, from power-on: baseline for the U14 swaps (U7 not touched again until they're done) | 2 | `romreads` ×2 | **108, 65** (`$DF`) | `cart-reads/logs/romreads-2026-11-10T22-32-02-ACE_2MHz_RAM2303_U14orig_base1`, `…T22-36-56-…base2` |
| 2026-11-10 23:06–23:16 | ACE, the same (2303 in U7, untouched; VGA out), **U14 the new 74HC00 from the Digi-Key order**, a TI SN74HC00N, lot `54AG5VM G4` (owner's photo), from power-on | 2 | `romreads` ×2 | **0, 0** (0 in every 128-pass interval), against 108, 65 with the original U14 just before | `cart-reads/logs/romreads-2026-11-10T23-05-58-ACE_2MHz_RAM2303_U14newHC_run1`, `…T23-10-51-…run2` |
| 2026-11-10 23:19–23:29 | ACE, the same, **the original U14 (`63ANVHK E4`) back** (A/B/A) | 2 | `romreads` ×2 | **157, 110** (`$DF`): the failures return. **U14 is confirmed as a cause**: with the 2303 untouched in U7, the original TI lot fails (108, 65; 157, 110) and the new TI lot doesn't (0, 0). Two parts each decide the fault: the RAM (Hitachi clean with this U14) and U14 (new lot clean with this RAM) | `cart-reads/logs/romreads-2026-11-10T23-19-16-ACE_2MHz_RAM2303_U14orig_again1`, `…T23-24-11-…again2` |
| 2026-11-10 23:44–23:54 | ACE, the same (2303 untouched), **U14 a TI SN74HCT00N, lot `18ANHYM G4`** (TTL input thresholds: `RB` and `WB` let go later after `PHI2` falls) | 2 | `romreads` ×2 | **0, 0** (0 in every 128-pass interval), against 157, 110 with the original 74HC00 just before. Fits a hold margin at `PHI2`'s fall (the RAM released too soon), though a hold margin doesn't by itself explain why 1 MHz is clean | `cart-reads/logs/romreads-2026-11-10T23-44-02-ACE_2MHz_RAM2303_U14HCT_run1`, `…T23-48-55-…run2` |
| 2026-11-11 00:15–01:11 | ACE, the same, not powered down since the HCT runs (2303 in U7, **74HCT00 in U14**, VGA out, J1 on 2 MHz): **soaking the candidate fix, reads and writes** | 2 | `romreads` ×6 and `ramwrites` ×6, alternating | **all 0**: 12,288 `romreads` passes (about 200 million pointer reads) and 384 `ramwrites` passes (about 66 million bytes written over `$1000`–`$7FFF` and read back), no byte read or stored wrong, no code-sum failure. The 74HCT00's later `WB` corrupts no write | `cart-reads/logs/soak-ACE-HCT-2303.summary`; `romreads-2026-11-11T00-15-18-…U14HCT_soak_romreads1` to `ramwrites-…T01-06-17-…soak_ramwrites6` |
| 2026-11-11 11:18–11:39 | ACE, BIOS 2.x, **J1 on 1 MHz**, 2303 in U7, **74HCT00 in U14**, SW69-6 open, VGA out, **the hand-built 1 MB Flash Cart** in J17 (loader image `CartReads-1M.crt`), from power-on: does the U14 fix cure the cart's `$FF` reads? (owner's go/no-go) | 1 | `step4d` ×16 | **1,134, 1,519, 1,749, 1,892, 2,147, 2,084, 2,096, 2,216, 2,206, 2,302, 2,260, 2,244, 2,223, 2,235, 2,284, 2,298**: no change from before the fix (2,247 on 2026-11-10). The same signature (pointer `$CF`→`$EF`/`$FF`, `$D7`→`$F7`, D5 and D4) and the same warm-up climb. **The 74HCT00 cures the no-cart 2 MHz fault, not the 1 MB cart's** | `cart-reads/logs/step4d-2026-11-11T11-18-39-1M_1MHz_U14HCT_2303_run01` to `…T11-37-55-…run16` |
| 2026-11-11 11:40–11:59 | ACE, the same, **the 512 KB Flash Cart** in J17 (`CartReads-512K.crt`, not reflashed since 2026-11-09), from power-on (runs 2–8 after a RESET: the loader hung when the daemon was restarted) | 1 | `step4d` ×8 | **0 in all eight.** The fault needs the 1 MB cart. Next: an ultrasonic clean of the 1 MB cart for flux residue (owner's top suspect is the build), then the same 8-run retest: [`CART-CLEAN.md`](CART-CLEAN.md) | `cart-reads/logs/step4d-2026-11-11T11-40-41-512K_1MHz_U14HCT_2303_run01`, `…512K_1MHz_U14HCT_2303_run02`–`08` |
| 2026-11-11 12:10–12:29 | ACE, BIOS 2.x, **J1 on 1 MHz**, 2303 in U7, **74HCT00 in U14**, **SW69-6 closed** (every I/O select connected, the machine's normal setup), VGA out, no cart, the Promaster CF card: **does everything else U14's `WB` strobes still take writes?** (the soak covered the main RAM only) | 1 | AC6502-ACE `Tests/check-ram.mjs` (10 restarts, 3 runs); `hctwrites` | **all 0.** Banked RAM: 3 runs, 12 of 12 sections each, 0 failures (every byte of all 256 banks of both windows, three patterns). `HW_PRESENT` `$FF` on 9 of 10 restarts; restart 2 gave `$BF`, the SID missed at boot (the known detection fault, `archive/bios-plan/BIOS-PLAN.md`), not a write. RTC: 256 NVRAM bytes × 6 patterns × 32, 49,152 writes read back, 0 wrong, contents restored and verified. CF: 64 sectors at LBA `$2000` × 4 patterns × 4, 512 KB written and read back through the BIOS, 0 wrong, 0 command errors | `cart-reads/logs/check-ram-2026-11-11-1MHz-U14HCT-IO6closed.txt`, `cart-reads/logs/hctwrites-2026-11-11T12-28-23-1MHz_U14HCT_IO6closed_promaster` |
| 2026-11-11 13:00–13:12 | ACE, BIOS 2.x, 1 MHz, **IO5 disabled on the ACE (its own R6551AP deselected) and a COB Serial Card 1.0 in the slot at IO5**, with **an R65C51P2**, **JP2 and JP3 soldered closed** (R1, 1 MΩ across XTLI–XTLO, and C7, 22 pF from XTLI to ground: the circuit WDC's W65C51 needs) and CTS EN grounded: **does the R65C51P2 run with that crystal circuit?** | 1 | `acectl info`; `aciareads`; `loadloop.mjs`, 100 loads | **Yes, all clean.** BASIC answered over serial; XMODEM loaded `aciareads`, which read the ACIA's registers 6.3 million times with 0 wrong; 100 XMODEM loads and RUNs gave 0 replays and 0 errors. So the R65C51P2's failure in the ACE (2026-11-10) was the ACE's bare Y1, as suspected: the CMOS part needs the 1 MΩ feedback resistor and 22 pF | `cart-reads/logs/aciareads-2026-11-11T13-02-56-1MHz_SerialCard_R65C51P2_JP2JP3`, `cart-reads/logs/loadloop-2026-11-11T13-04-33-1MHz_SerialCard_R65C51P2_JP2JP3.json` |
| 2026-11-11 16:29–16:39 | ACE, BIOS 2.x, J1 on 1 MHz, 2303 in U7, 74HCT00 in U14, SW69-6 open, VGA out, IO5 back on, **the 1 MB Flash Cart after an ultrasonic clean** (flux remover, then IPA in a jar in the bath; `CART-CLEAN.md`), from a RESET | 1 | `step4d` ×8 | **1,016, 1,447, 1,750, 1,918, 2,168, 2,288, 2,409, 2,505**, against 1,134, 1,519, 1,749, 1,892, 2,147, 2,084, 2,096, 2,216 before the clean: **no change**. The same signature (`$CF`→`$EF`/`$FF`, `$D7`→`$F7`) and warm-up climb. **Not flux residue** (the owner's lead): the cart stays retired until the JLCPCB 1 MB cart | `cart-reads/logs/step4d-2026-11-11T16-29-21-1M_cleaned_1MHz_run01` to `…T16-38-21-…run08` |
