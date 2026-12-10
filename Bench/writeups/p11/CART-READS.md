> **Moved 2026-11-28.** CART-READS' record is now in the repositories: the sessions in AC6502-ACE `Bench/LOG.md` (2026-11-09 and 2026-11-10) with their logs in `logs/2026-11-09-cart-reads/` and `logs/2026-11-10-cart-bisection/`, the KIM's run of the cart in AC6502-KIM `Bench/`, and what they found in AC6502-VCS `Bench/FLASH-CART-READS.md`. The programs and runners are `Tools/bench/` in every repository.

# CART-READS: the `$FF` cart reads on the ACE (`PLAN.md` P11)

**Answered 2026-11-21: [`CART-READS-2026-11-21.md`](CART-READS-2026-11-21.md).** The failures need the Alliance RAM in U7,
a CF card and the 1 MB cart together; the cart is cleared, and the fix belongs to the ACE (`PLAN.md` P18).

**Closed 2026-11-10.** The cause is an intermittent fault on the hand-built 1 MB cart, landing on the thin D5 margin
both machines show at 2 MHz. The carts are retired from testing (owner); the machines' stability goes on in
[`STABILITY.md`](STABILITY.md). Digest: https://claude.ai/artifact/XqhFqG2WEN2u7hrk2uYdJB

**Revised 2026-11-11 ([`P11-RESULTS.md`](P11-RESULTS.md)).** The "intermittent fault on the 1 MB cart" wasn't
established: the tap and reflow results came before we learned that the failure rate swings between 0 and about
1,000 with power cycles and refitting alone. What is established: the fault needs the 1 MB cart (the 512 KB cart gave
0 in 8 runs in the same ACE that morning), and the 74HCT00 in U14 that cures the 2 MHz fault doesn't cure it (1,134 to
2,302 per run at 1 MHz). Build or design is open. Next: an ultrasonic clean ([`CART-CLEAN.md`](CART-CLEAN.md)), then
the JLCPCB 1 MB cart.

**Later, 2026-11-10 evening (`STABILITY.md`):** that thin margin is a pair of parts on the ACE: an Alliance RAM in U7
and a U14 74HC00 that releases `RB` early after `PHI2` falls. A 74HCT00 in U14, or a Hitachi RAM, removes it. State A
here, the R65C51P2, was run there: it doesn't work in the ACE.

Opened 2026-11-09 from P11, *What's known*. Paper review done; nothing run at the bench yet. The machine is the owner's
ACE Board Rev 1.0 with the ACE RAM Patch Rev 1.1, a PICOVDP and BIOS 2.x, at 1 MHz.

**The question.** On that ACE, with the 1 MB Flash Cart, about one `lda (zp),y` read in 10,000 of cart pages `$CFxx`
and `$D7xx` comes back wrong. P11 recorded this as an I/O-select glitch on U19. This file checks that claim against the
logs and the netlist, and sets out bench steps that find the cause without a scope.

## What the logs already show

From `archive/flash-cart-bringup-2026-11-09/banktest/` (`rt-ace.txt`, `ace-out2.txt` and the `.crt` images):

1. **Every failed read returned `$FF`.** `ReadTwice` reads each byte with `lda` and then `cmp`, and on a mismatch prints
   the `lda` value and a third read. Over both runs there were 347 mismatches. In 192, the `lda` read `$FF` and the third
   read was right. In the other 155, the `lda` read matched the third read, so the `cmp` read was the wrong one (its
   value isn't printed). There was no third kind: no partly corrupted byte, and no byte from somewhere else.
2. **The bank test agrees.** In `ace-out2.txt`, 31 bank sums were off, and every one was high, by 1 to 240. That is one
   byte per bank read as `$FF` instead of its true value.
3. **Each failure is a single read.** The third read matched the image all 347 times, so the bank register never moved
   and nothing stayed wrong.
4. **The data and the low address byte don't matter.** In the failures, each bit of the true value and each of A0–A7
   is set about half the time.
5. **The page pattern is also a data pattern.** In `lda (zp),y` the pointer's high byte, read from zero page in the
   cycle before, is the page. So "A8–A10 high, exactly one of A11 and A12" also says "the pointer byte has D0–D2 set and
   exactly one of D3 and D4". A13, which is the pointer byte's D5, is 0 on every failing page.

## Why the U19 explanation doesn't hold

The ACE Board Rev 1.0 netlist, exported with `kicad-cli` as `Tests/check-schematics.mjs` does, shows the following.

- **No chip select can make anything drive the data bus while `PHI2` is low.** The RAM, ROM, banked RAM and RTC take
  `/OE` from `RB`, and the CF card takes `/IORD` from it. `RB` is U14's NAND of `RWB` and `PHI2`. The VIA, the ACIA and
  the SID drive the bus only while `PHI2` is high. The VDP's strobes come from U20, which is enabled by `PHI2`. U19's
  outputs reach only chip selects, U20, and the bank latches' output enables (which drive the banked RAM's address pins,
  not the data bus). So a glitch on U19 while `PHI2` is low turns on no driver, and it is over about 470 ns before
  `PHI2` rises.
- **No I/O device answered.** Had the CF card or the VIA driven the bus, the failures would read register contents.
  They read `$FF` at every register offset. `$D708` and `$D768` failed, for example, and both map to the VIA's T2 low
  counter, which counts down every cycle.
- **Removing the CF card moved the failures.** It raised the `$D7xx` failures about twentyfold (from 1.1 to about 23
  per pass). The CF card is wired to D0–D7, A0–A2 and the strobes. It isn't wired to the VIA's select. A change in
  the data bus's load moving the failures fits a data-bus problem. A decode fault wouldn't move that way.
- **U19 can't tell `$CF` from `$CC`.** U19 sees only A10–A15. If A14 lags, pages `$CC`–`$CE` and `$D4`–`$D6` pass
  through the same I/O slots as `$CF` and `$D7`. They never failed.

## Where `$FF` comes from

- **The ACE has no pull-ups on D0–D7**, in the Rev 1.0 netlist or on the CF Adapter. On the KIM, an undriven read
  returns the last byte on the bus (`archive/bios-plan/BIOS-PLAN.md` B3). If the ACE behaves the same way, a `$CFxx` read that nothing
  answered would return `$CF`, the pointer byte just read. It returned `$FF`. The ACE's open bus hasn't been measured
  (step 2).
- **The cart returns `$FF` for any address with A13 set.** In `ReadTwice-1M.crt`, bank 63 (the fixed bank) holds code
  only at `$E000`–`$E1FF` and at the vectors, and pages `$E2`–`$FE` are all `$FF`. With A13 at 1, FA13–FA18 are all 1
  (each is `Bn OR A13`), and `CE2B` deselects U2, so the read comes from U1's bank 63. A read meant for `$CFxx` gets
  `$EFxx`, and one meant for `$D7xx` gets `$F7xx`. Both are `$FF`. That holds for banks in U1 and in U2, and banks in
  both chips failed.

So the failing reads behave as if the address had A13 set. With D5 set, the pointer bytes `$CF` and `$D7` become `$EF`
and `$F7`.

## Hypotheses

- **H1. The CPU misreads the pointer byte.** It latches `$EF` for `$CF` (or `$F7` for `$D7`) from zero page and then
  really reads `$EFxx`. In `(zp),y`, the address of the read comes from the cycle before it. That would explain how
  something in that cycle spoils a read hundreds of nanoseconds later: the read is aimed at the wrong address from its
  start. The timing at the end of the pointer cycle is tight. When `PHI2` falls, three things happen within a few tens
  of nanoseconds:
  - the CPU latches the byte (the W65C02S needs the data held for 10 ns);
  - `RB` rises and the RAM lets go of the bus (the RAM's datasheet gives only a maximum time for that);
  - the CPU's address lines start moving to `$CFxx`, six of them rising.

  In `lda $CF00,y` run from the cart, the operand byte comes from the flash, and the change from `$E0xx` to `$CFxx`
  raises no line above A11 (A13 falls). That fits "never fails", and the CF card's load on the data bus fits too. If H1
  holds, the fault is the ACE's read timing, not the cart.
- **H2. The cart sees A13 high.** The CPU puts out `$CFxx`, but the cart's `A13` net reads high. That net runs from
  finger 12 to U5, U6 and U7. This 1 MB cart had faults in that area at bring-up (FA13, at U6), so H2 stays on the list.
  But a glitch would have to last until the end of `PHI2` high, about 1 µs after any edge.
- **H3. The cart didn't drive the bus, and the bus floats to `$FF`.** This is only possible if step 2 shows that the
  ACE's open bus reads `$FF`.
- **H4. P11's U19 glitch**, through a mechanism not yet found. Step 5 tests it directly.

## Results so far

The programs, the runner and the logs are in `cart-reads/` (`romreads.asm`, `openbus.asm`, `run.mjs`,
`summarise.mjs`, `logs/`). Both programs were checked first in AC6502-EMULATOR, including a test build that fakes
mismatches.

- ✅ **Step 1, 2026-11-09: no failures without the cart.** The setup was CF card in, all SW69 positions on and BIOS
  2.x. Each run made 2,048 passes of ReadTwice's exact `(zp),y` loop over ROM pages `$C0`–`$FF`: about 1 million reads
  each of `$CFxx` and `$D7xx`, and 67 million in all. One run was cold, straight after power-on, and one was after
  about 20 minutes on. Both had **0 mismatches**. With the cart, the same number of page reads gave 126 failures at
  `$CFxx` (`rt-ace.txt`, first run), so about 250 were expected here across the two runs. The ACE runs the same
  instruction sequence on the same addresses, with the same U19 transients selecting the CF card and the VIA, and reads
  its own ROM perfectly. **So the cart's presence is needed for the failures.** That rules out H1 in its ACE-only form,
  and it rules out H4 in any form where U19's glitch alone corrupts a read.
- ✅ **Step 2, 2026-11-09: the ACE's open bus is the last byte on the bus.** Pages `$8C`–`$8F` were read 16 times
  over with `lda abs,y` and with `lda (zp),y`. In both runs, every one of the 32,768 reads returned the page number,
  which is the byte the CPU had just read. None was `$FF`. The first run had SW69 position 4 open with the CF card in;
  the second had position 4 closed with the card out. **So a cart read that nothing answered would have returned `$CF`
  or `$D7`, not `$FF`, and H3 is out.** The failing reads' `$FF` was driven by a chip. The cart's own bank-63 padding
  (A13 seen as set) is the candidate that gives exactly `$FF`.

- ✅ **Step 3, 2026-11-09: the bad reads come from bank 63, at the A13-set address.** The 1 MB cart was flashed with
  the fingerprinted loader image (`CartReads-1M.crt`, crc32 `c39505a9`, verified) and run with `cartreads.asm`: 64
  passes of every window bank, 4.2 million reads per page. There were 4,393 failures at `$CFxx`, 186 at `$D7xx`, and
  none at `$CExx` or `$D6xx`. Not one bad read was `$FF`, and every bad `lda` value maps to one source address:
  `$CFxx` read from `$EFxx` (111 times, A13 set) or from `$FFxx` (99 times, A13 and A12 set), and `$D7xx` read from
  `$F7xx` (5 times, A13 set). Three of the `$FFxx` reads are the loader's own vectors (`$37` at `$FFFA`, `$00` at
  `$FFFC`), which confirms that page. Bits only ever went from 0 to 1, and only A13 and A12. The rate is higher than
  on the archived image (about 1 in 1,000 reads of `$CFxx`).
- ✅ **Step 4, widened, 2026-11-09 (`step4.asm`): only `(zp),y` failed, and nothing that the cart can't answer.** It ran
  13 conditions interleaved, about a million reads each. `(zp),y` on cart `$CF` gave 1,357 failures and on cart `$D7`
  121, all from `$EFxx`, `$F7xx` or `$FFxx` again. `abs,y` from RAM at `$00C0`, `$0F00`, `$4000`, `$6000`, `$1700` and
  `$4100` gave 0, 0, 1, 0, 0 and 0. `(zp),y` reads of RAM `$4F`/`$57` and of the ACE's ROM at `$AF`/`$B7`, with the
  cart fitted, gave none, and neither did cart `$CE`. The loop ran from RAM at `$08xx`, so A13 was 0 in every cycle
  of the instruction, and the bad address bit isn't left over from an earlier cycle.
- ✅ **Step 4b, 2026-11-09 (`step4b.asm`; 11 of 16 passes before a reset ended it): the failures follow the address,
  not the instruction.** Each mode was run with the cycle before the data read at the same zero-page address:

  | Pointer or operand at | `(zp),y` → `$CF` | `abs,y` → `$CF` |
  |---|---|---|
  | `$3B`/`$3C` | 785 | 376 |
  | `$C3`/`$C4` | 0 | 0 |
  | `$A3`/`$A4` | 0 | 0 |
  | `$7E`/`$7F` | 0 | (not run) |

  `(zp),y` with the pointer at `$3B`/`$3C` gave 41 at `$D7`. The target's low byte (Y) makes no difference: across
  600 records, every bit of it is set about half the time. Neither does the bank, nor the flash's own bytes at offsets
  `$3B`/`$3C`, which the always-enabled U1 is reading internally during those cycles.

- ✅ **Step 4c, 2026-11-09 (`sweep.asm`): which zero-page addresses fail.** The pointer was moved through all 196
  free addresses (`$04`–`$22`, `$3A`–`$DE`), about 64,000 reads of cart `$CF` at each. 21 addresses failed. The strong
  ones have the pointer's high byte at `$08` (34), `$18` (68), `$0C` (12), `$1C` (22), `$3C` (52), `$4C` (40), `$5C`
  (60), `$8C` (40) or `$9C` (54). So its low nibble is 8 or C, and at most one of A5–A7 is set: `$6C`, `$7C`, `$AC`
  and `$BC` gave 0, and `$CC` and `$DC` gave 1 each. The rest gave 1 to 7 at scattered addresses.
- ✅ **A13 is high at the cart at the end of the cycle, not only at its start.** In step 3, 174 of the 400 records
  were in U2's banks, and they returned U1's bank-63 data. U2 hands the bus to U1 only through `CE2B` and `CE1B`,
  which follow A13 combinationally. So A13 at U5 was 1 when the CPU sampled the data.
- ✅ **Step 4d, 2026-11-09 (`step4d.asm`), with all four settings of SW69 positions 4 and 6.** About a million reads
  per condition. The reference `(zp),y` with the pointer at `$3B` gave:

  | SW69-4 (CF) | SW69-6 (VIA) | cart `$CF` | cart `$D7` |
  |---|---|---|---|
  | closed | closed (step 4) | 1,357 | 121 |
  | closed | open | 1,135 | 256 |
  | open | closed | 222 | 1,411 |
  | open | open | 48 | 782 |

  The pointer at `$9B` matched these within about 10 %. Pointers `$8F` and `$97`, aimed at the CF and VIA windows,
  never failed when the window was empty, or when it held the CF card's registers. (With the VIA's select connected,
  `$97xx` reads the VIA's timers, which change between reads, so that condition was ignored there.) **The CF card's
  select is the main lever, and it works as a seesaw.** With it connected, `$CF` fails and `$D7` is quiet. With it
  disconnected, `$CF` mostly stops and `$D7` fails instead. The archive's run with the CF card pulled showed the same
  swap. Under P11's U19 reading, a lagging A14 makes `$CFxx` pass through `$8Fxx` (the CF select) and `$D7xx` through
  `$97xx` (the VIA select). So P11's suspect, the unqualified U19 select, is in the mechanism after all. It doesn't
  answer the bus, though: it shapes an analog disturbance.

- ✅ **Step 6 (part), 2026-11-09: the 512 KB cart doesn't fail.** It was flashed with `CartReads-512K.crt` (crc32
  `5747c0f7`), whose banks `$00`–`$3E` and fixed bank are byte for byte the 1 MB image's U1 half, and run with
  `step4d.asm`. The runs went to the 512 KB cart and to the 1 MB cart in turn, in the same ACE:

  | Cart, setting | `$CF` @`$3B` | `$D7` @`$3B` | `$CF` @`$9B` |
  |---|---|---|---|
  | 512 KB, after a reset, SW69 4 and 6 closed, banks `$00`–`$3E` | 0 | 0 | 0 |
  | 512 KB, after a reset, the same (stopped by a hang after 6 passes) | 0 | 0 | 0 |
  | 512 KB, from power-on, SW69-6 open, banks `$00`–`$3E` | 0 | 0 | 0 |
  | 512 KB, straight after, SW69-6 open, all bank values | 0 in U1's banks | 0 in U1's banks | 0 |
  | **1 MB, put straight back, from power-on, SW69-6 open** | **768** | **770** | **828** |
  | **1 MB, fingers cleaned with IPA and reseated, from power-on, SW69-6 open** | **132** | **1,653** | **384** |
  | 1 MB, **in today's KIM** (BIOS 1.6; CPU, RAM, ROM and Serial Card only) | 0 | 0 | 0 |

  **The 1 MB cart works perfectly in the KIM** (2026-11-10). The image, program and pointer addresses were the same as
  on the ACE, with about a million reads per condition. That machine had its Keypad Card and breadboard disabled, so
  only the CPU, RAM, ROM and the Serial Card were on the bus. The cart's A13, A12 and GND paths also meter clean (0 Ω
  to every input, open to their neighbours).

  The 1 MB cart's failures fall evenly between its chips: 51/49, 62/38 and 54/46 in U1's and U2's banks. Its U1 holds
  the same data as the 512 KB cart's U1. Two things on the 512 KB cart are not yet explained. Straight after its first
  power-on, it failed at about the 1 MB cart's rate for one pass (75 at `$CF`), and then the ACE reset itself with
  nobody touching it. Later, one run stopped with the ACE hung. Both happened with SW69-6 closed, while the program was
  reading the VIA's registers. A cart not yet fully seated is one explanation.
- **A side finding: undriven reads on the ACE can lose D4.** In the last 512 KB run, the reads that nothing answered
  (the absent U2's banks and the empty `$97` window) sometimes came back with bit 4 cleared: `$D7` as `$C7`, `$97` as
  `$87`. Step 2 couldn't see this, because pages `$8C`–`$8F` have D4 = 0. So an empty-window test only holds for bytes
  with D4 clear. Something on the ACE pulls D4 down weakly. The PICOVDP's RP2040, whose pins start with pull-downs, is
  a suspect. Not chased further here.

**The KIM's circuit is the ACE's (checked against the netlists, 2026-11-10, at the owner's prompting).** Today's KIM
is the VCS Main Board Rev 1.0, the passive Backplane Helper, and the COB Serial Card Rev 1.0. Its RAM `/CE` (A15),
`/OE` (`RB`) and `/WE` (`WB`), its `RB`/`WB` gates (U5, NAND of `RWB` and `PHI2`), and its ROM select (`REB`, from
NANDs of A13, A14, A15 and `HRDB` in U4/U7) are gate for gate the ACE's (U14, U11, U16). The Serial Card's 74HC138
(U2) decodes A10–A15 with no `PHI2` exactly as the ACE's U19 does, with the same outputs. The CPU, RAM and ROM parts
are the same. **So the read-hold race and U19's unqualified glitch are on the KIM too, and the KIM doesn't fail.**
Neither is the cause on its own, and a glue-logic change is not indicated. The difference is physical: the other
parts that stay on the ACE's bus with their selects open (the VIA, ACIA, ARMSID, PICOVDP, RTC, banked RAM, bank
latches, CF adapter and card), and the ACE's PCB. Next is a bisection, with no scope needed. Pull one socketed part
at a time and rerun the 1 MB cart's step 4d (SW69-6 open, from power-on, about 2 minutes) after each: the CF card,
the ARMSID (U9), the PICOVDP (U3), the VIA (U2), the RTC (U18), and the banked RAM and latches (U15, U21, U22). If
the failures survive with the ACE stripped to the KIM's parts, it's the board itself. The procedure, with a 2 MHz run in every state, is in *The
bisection* below.

**Standing after the cart swap (superseded by the KIM comparison above).** In this ACE the fault needs **the 1 MB cart**. The ACE alone doesn't fail, and the
512 KB cart, with the same U1 data, doesn't fail in about 3 million reads. The ACE's unqualified U19 select still
shapes it (the SW69-4 seesaw), so the ACE supplies the disturbance and the 1 MB cart is the one that can't tolerate
it. Two explanations remain:
- **The 1 MB cart's build:** a marginal joint or contact on its `A13`, `A12`, `GND` or `VCC` path. This cart had its
  `A13`/FA13 area (U6, U3) reworked and its flux cleaned at bring-up.
- **The 1 MB build itself:** the fitted U2 adds load on A0–A12, D0–D7 and FA13–FA18, and a second active chip. Only a
  second 1 MB cart, or this one with U2 lifted, would tell.

Next, all without a scope:
1. ✅ Clean the 1 MB cart's fingers with IPA, reseat it, and rerun step 4d (SW69-6 open, from power-on). Done on
   2026-11-10: it still fails at about the same total rate (above), so dirty fingers weren't the cause.
2. Measure with a multimeter, on both carts, the resistance from finger 12 (`A13`) to U5 pins 2 and 13, U6 pins 2, 5,
   10 and 13, and U7 pins 2 and 5; from finger 14 (`A12`) to U1 and U2 pin 12; and from fingers 1 and 40 (`GND`) to
   every chip's ground pin. Look at the same joints under the microscope.
3. If both are clean, reflow the `A13` net's joints and U5/U6/U7 on the 1 MB cart, then rerun.

**Standing after step 4d.** H3 is out. H4 as first written is out (no device answers the bus), but U19's glitch is
part of the cause. H1 is out only in two forms: the ACE never fails without the cart (step 1), and the instruction
doesn't matter (step 4b). **Still standing, and now the favourite: the CPU latches the pointer byte with D5, and
sometimes D4, wrongly set.** The pointer byte is latched as `PHI2` falls, in the same few nanoseconds in which the RAM
lets go of the bus, the address moves to `$CFxx`, and U19's select glitches. If the latch catches a disturbance, the
wrong address holds for the whole cycle, which fits the U2 evidence. What the cart adds is not known. It may load A14
and A15 so that the glitch happens, or the disturbance may reach the CPU through the cart's supply or ground. **H2
(this cart's own A13 net) can't be ruled out yet:** with a cart fitted, no ACE chip answers at `$C000`–`$FFFF`, so
nothing can show the CPU's real address. The tests that separate them are physical:
- the 512 KB cart, a second build of the same design, in the same ACE;
- the 1 MB cart's fingers cleaned and the cart reseated;
- on paper, the ACE Rev 1.0 PCB: which traces run beside D5 and D4 near the CPU and RAM, and beside `/$8C00`,
  `/$9400` and A12–A14.

**Standing after step 4b (superseded above).** H3 and H4 are out, and so is H1 in both of its forms: the ACE alone
never fails (step 1), and the instruction doesn't matter (step 4b). The failure needs the cart as the target, and the zero-page bytes at
`$3B`/`$3C` (not at `$C3`/`$C4`, `$A3`/`$A4` or `$7E`/`$7F`) in the cycles before. It lands at the flash as A13, and
sometimes A12, read as 1 for a whole read cycle. Something has to remember a disturbance from early in the cycle
until `PHI2` falls. A candidate, not yet checked, is an address-transition latch inside the SST39SF040. Many NOR
flash parts detect an address change and latch the sensed data, so a glitch on A12 or A13 at the transition could be
held for the whole cycle. Still open: whether the disturbance starts on the ACE's address bus or on the cart. Next:
a finer sweep of the pointer's address, to find which bits of `$3B`/`$3C` matter, and the 512 KB cart.

**Standing after steps 1 and 2:** H2 (the cart decodes A13 as set) leads. H1 survives only if the cart's load on the
data bus is what makes the ACE misread the pointer byte. Step 1 had no reference run in the same session, so step 3
must first show that the cart still fails today. Step 3's fingerprint then tells whether the bad reads come from bank
63. Step 4, moving the code around RAM, and step 6, the 512 KB cart and cleaning the fingers, tell H2 from the
loading form of H1.

## The bisection, with 2 MHz alongside (from 2026-11-10)

**Why the two run together.** The owner pulls the ACE's socketed parts one at a time to find what makes the 1 MB
cart fail. Each state of the board is also run at 2 MHz, because P11's serial fault may be the same kind of problem,
a data bus too heavily loaded for its weakest driver. Running both speeds in each state answers two questions:

- **What kind of fault the cart reads are.** A race at the edge, such as the CPU latching the pointer byte as `PHI2`
  falls, happens at the same point in the cycle at either speed, so its rate per read should change little at 2 MHz. A
  margin problem, such as a line that hasn't settled in time, gets worse when the cycle is halved. Then the rate rises
  steeply at 2 MHz, and states that are clean at 1 MHz may fail.
- **Whether the ACIA's reads share the cause.** `aciareads.asm` reads the R6551's control and command registers
  about a million times each and counts every wrong value. If its 2 MHz errors fall as parts come off the bus, the
  serial fault is bus loading, the same family as the cart reads. If they stay the same however bare the bus is, it's
  the ACIA itself.

**The ACE's clock.** On the Rev 1.0 board, J1 (PHI2 SELECT) pin 2 is `PHI2`; pin 1 is U5's 1 MHz tap and pin 3 its
2 MHz tap. The ARMSID (U9 pin 6) is wired to the 1 MHz tap whichever way J1 is set. So at 2 MHz the ARMSID's clock is
out of step with the CPU's, and U19's unqualified select could let it drive the bus at the wrong time. That is why the
ARMSID comes off first: every 2 MHz run after the baseline is free of it.

**The fixed conditions.** Every run uses the 1 MB cart with `CartReads-1M.crt`, SW69 position 6 (the VIA) open and
the other positions closed, as the last 1 MB runs did. Each run starts from power-on, and nothing goes in the `BUS`
slot (J18). Every change to a part or to J1 is made with the power off. Two runs each time the board is changed:

1. J1 on pins 1–2 (1 MHz), power on: `step4d` (about 2 minutes), then `aciareads` (about 15 seconds).
2. Power off, J1 to pins 2–3 (2 MHz), power on: the same two programs (about half the time). Power off, and J1 back
   to pins 1–2.

The agent runs `cart-reads/daemon.mjs` for the whole session and queues each run with `--after-boot`, so a run goes
only to the cart that has just started up.

**What counts as clean.** The measure is the sum of step 4d's three reference conditions (`$CF` and `$D7` with the
pointer at `$3B`, and `$CF` with it at `$9B`). The full ACE gave 2,366 and 2,169 in the last two runs. A board
state is **failing** at 50 or more, **clean** at 0, and anything between is run again. Removing the CF card is known
to move failures from `$CF` to `$D7` rather than stop them, which is why the sum is used.

**The states, cumulative.** Each part stays out once it has come out. Mark each chip's orientation before pulling it.

| State | Taken out | On the bus afterwards, besides CPU, RAM, ROM, ACIA and glue logic |
|---|---|---|
| S0 | nothing (the baseline) | VIA, PICOVDP, ARMSID, RTC, banked RAM and latches, CF adapter and card |
| A | R6551AP swapped for the R65C51P2, then put back (see below) | as S0 |
| S1 | ARMSID (U9) | VIA, PICOVDP, RTC, banked RAM and latches, CF |
| S2 | CF card and CF adapter (J21) | VIA, PICOVDP, RTC, banked RAM and latches |
| S3 | PICOVDP (U3); the `D4` pull-down suspect too | VIA, RTC, banked RAM and latches |
| S4 | RTC (U18); it loses the time and the NVRAM settings | VIA, banked RAM and latches |
| S5 | banked RAM (U15) and both bank latches (U21, U22) | VIA |
| S6 | VIA (U2); the keyboard stops, serial still works | nothing: the KIM's set of parts |

The BIOS probes every one of these parts (`HW_PRESENT`), so the ACE starts with any of them missing.

**State A: the R65C51P2** (P11 step 4). With the board as in S0, U4's R6551AP is swapped for the R65C51P2, and the
pair of runs is made. To be accepted as genuine, it must give a clean loader banner and complete output at 1 MHz.
A relabelled WDC W65C51N would fail that, because its `TDRE` bit always reads 1: the BIOS would write bytes faster
than they leave, and the output would be garbled. Photograph its markings. Its 1 MHz run is its baseline, and its
2 MHz `aciareads` shows whether a CMOS ACIA reads cleanly where the NMOS one doesn't. The R6551AP goes back in U4
before S1, because the BOM part is the one the bisection is about.

**Reading the result.**
- **The failures stop at a state.** Confirm with two more runs at 1 MHz. Put back only the part last removed: the
  failures should return. Then start from the full ACE with only that part out: they should stay away. If both hold,
  that part is the cause. If putting it back alone doesn't bring them back, it is the total load on the bus. Then the
  parts are added back in reverse order to find where the failures return.
- **They never stop: S6 still fails.** The ACE's own PCB is the difference from the KIM. Next come the PCB review
  (which traces run beside `D4`, `D5` and A12–A14) and the 100 pF test on `D5` (step 8 of the plan below).
- **At each state, the 2 MHz runs** say which kind of fault the cart reads are (above) and whether the ACIA's errors
  follow the bus load.

**Extra runs at 2 MHz, with no cart.** In S0 and in the last state, `romreads` runs without the cart at 2 MHz, from
the BASIC prompt with `run.mjs` (the daemon is stopped for it). At 1 MHz the ACE read its own ROM perfectly
(step 1). If it doesn't at 2 MHz, the ACE has a fault of its own at that speed, cart or no cart. The 512 KB cart at
2 MHz is optional, after the last state.

**Not covered.** P11's serial fault was seen under BIOS 1.6, and these runs use BIOS 2.x. P11 work item 2 (BIOS 1.6
and 2.x with `acectl`) stays open.

### The next round (2026-11-10, after the 2 MHz finding)

1. **The cart cooling test, on the ACE.** BIOS 2.x, J1 at 1 MHz, the ACE warm. The 1 MB cart, cooled outdoors
   (about 45 °F) in a sealed bag, goes straight in, and `step4d` runs back to back for about 10 minutes. If the cart's
   temperature matters, the counts start near the cold morning's 20 and climb; if not, they start near the warm
   ACE's 600–700.
2. **The KIM as the control** (VCS Main Board, Backplane Helper, COB Serial Card, BIOS 1.6). First at 1 MHz with
   the now-warm 1 MB cart, `step4d` for about 20 minutes, matching the ACE's warm-up curve: the warm KIM run agreed
   on earlier. Then the cart out, its oscillator swapped for a 2 MHz can, and `romreads` run repeatedly for about
   20 minutes, cold to warm. If the KIM fails at `$DF` with A13 set, the fault is in the design the two machines share
   (CPU, RAM, ROM and glue logic). If it stays clean when warm, it's what the ACE adds: its other parts or its PCB.
   Then the bisection uses `romreads` at 2 MHz with no cart as its measure.

**2026-11-10, the KIM fails at 2 MHz too, on a different line.** Four `romreads` runs on the KIM at 2 MHz gave
34–54 failures each, all in the pointer bytes `$F3` and `$F1`, and every bad read came from the address with A10
set: D2 read as 1. On the ACE it is D5 (A13) in `$DF`, 1,027–1,275 per run. Both are a data line that should stay low
while most of the others rise from `$00`, latched high in the pointer byte read from RAM. So the mechanism is common
to the design the two machines share (CPU, RAM and their glue) at 2 MHz; the board decides which line gives way and
how often (about 25 times more on the ACE).

### Results

**2026-11-10, the bare ACE fails at 2 MHz with the cart's signature.** Without any cart, warm, at 2 MHz, step 1's
`(zp),y` reads of the ACE's own ROM failed 1,275 times in 2,048 passes (0 at 1 MHz). All were at page `$DF`, and
every bad `lda` returned the byte at `$FFxx`: the pointer byte `$DF` was taken as `$FF`, D5 read as 1, exactly as the
cart's `$CF` became `$EF`. Before the pointer's high byte, the bus holds `$00` (its low byte). For `$DF`, seven data
lines rise together while D5 stays low, the most switching of any page read; the cart's failing `$CF` and `$D7` are
six. So the mechanism is on the ACE's data bus (D5, sometimes D4), the 1 MB cart's extra load is what tips it over at
1 MHz, and `romreads` at 2 MHz with no cart is a better measure for the bisection than the cart.


| State | MHz | Ref. failures (`$CF`@3B + `$D7`@3B + `$CF`@9B) | `aciareads` failures (CTRL, CMD, $FF, $6F, $E3, RAM) | Log |
|---|---|---|---|---|
| S0, cold (first power-on of the day) | 1 | 20 (5 + 0 + 15) | 0, 0, 0, 0, 0, 0 | `step4d-2026-11-10T14-44-38-S0_1MHz`, `aciareads-2026-11-10T14-45-53-S0_1MHz` |
| S0, 5 min after power-on | 1 | 66 (15 + 0 + 51) | — | `step4d-…T14-49-57-S0_1MHz_rerun1` |
| S0, 7 min after power-on | 1 | 133 (34 + 0 + 99) | — | `step4d-…T14-51-13-S0_1MHz_rerun2` |
| S0, 8 min after power-on | 1 | 203 (58 + 0 + 145) | — | `step4d-…T14-52-47-S0_1MHz_warm3` |
| S0, 10 min after power-on | 1 | 241 (57 + 0 + 184) | — | `step4d-…T14-54-02-S0_1MHz_warm4` |
| S0, 11 min after power-on | 1 | 273 (83 + 0 + 190) | — | `step4d-…T14-55-19-S0_1MHz_warm5` |
| S0, 12 min after power-on | 1 | 370 (101 + 0 + 269) | — | `step4d-…T14-56-35-S0_1MHz_warm6` |
| S0, 14 min after power-on | 1 | 326 (83 + 0 + 243) | — | `step4d-…T14-58-21-S0_1MHz_warm7` |
| S0, 15 min after power-on | 1 | 558 (143 + 0 + 415) | — | `step4d-…T14-59-38-S0_1MHz_warm8` |
| S0, 16 min after power-on | 1 | 587 (172 + 1 + 414) | — | `step4d-…T15-00-54-S0_1MHz_warm9` |
| S0, 18 min after power-on | 1 | 581 (173 + 0 + 408) | — | `step4d-…T15-02-11-S0_1MHz_warm10` |
| S0, 19 min after power-on | 1 | 620 (159 + 0 + 461) | — | `step4d-…T15-03-27-S0_1MHz_warm11` |
| S0, 20 min after power-on | 1 | 615 (186 + 0 + 429) | — | `step4d-…T15-04-43-S0_1MHz_warm12` |
| S0, 21 min after power-on | 1 | 733 (218 + 0 + 515) | — | `step4d-…T15-05-59-S0_1MHz_warm13` |
| S0, 23 min after power-on | 1 | 707 (197 + 1 + 509) | — | `step4d-…T15-07-16-S0_1MHz_warm14` |
| S0, warm, **no cart** (cart outside cooling) | 2 | — | 0, 0, 0, 0, 0, 0 (1,048,576 reads each) | `aciareads-2026-11-10T15-11-16-S0_2MHz_nocart` |
| S0, warm, **no cart**: `romreads` (step 1's program) | 2 | **1,275, all at ROM page `$DF`** (2,048 passes); every bad `lda` (194) returned the `$FFxx` byte, A13 set | — | `romreads-2026-11-10T15-12-17-S0_2MHz_nocart_warm` |
| S0, warm, no cart, **BIOS 1.6**: `loadloop.mjs`, 100 XMODEM loads and RUNs of `nop.prg` (one block each) | 2 | 0 replays of old input, 0 errors | — | `loadloop-2026-11-10T15-19-17-bios16_2MHz_nocart` |
| S0, warm, no cart, **BIOS 1.6**: `romreads` | 2 | **1,027, all at page `$DF`**; every bad read returned the `$FFxx` byte (one was the third read; the summary's "other" is that, judged against the 2.x image) | — | `romreads-2026-11-10T15-26-22-bios16_2MHz_nocart` |
| S0, warm, no cart, **BIOS 1.6**: `aciareads` | 2 | — | 0, 0, 0, 0, 0, 0 | `aciareads-2026-11-10T15-31-19-bios16_2MHz_nocart` |
| **Cooling test:** ACE warm (on about 70 min), BIOS 2.x, the 1 MB cart after about 30 min outdoors, inserted cold; run 1 | 1 | **1,019** (328 + 2 + 689), in bursts (none in pass `$0E`, 112 at `$CF`@9B in pass `$0F`) | — | `step4d-2026-11-10T15-51-45-cooled_cart_1` |
| Cooling test, runs 2–8 (the next 9 minutes, the cart warming in the slot) | 1 | **0 in every run** | — | `step4d-…T15-53-02` to `…T16-00-26-cooled_cart_8` |
| Tap test A: hands off | 1 | 1 (0 + 1 + 0) | — | `step4d-…T16-04-25-tap_A_hands_off` |
| Tap test B: tapping the 1 MB cart's U5, U6, U7 and A13 area (harder as it went; the cart can't be kept from moving in J17) | 1 | **559** (19 + 528 + 12), starting about 30–40 s in | — | `step4d-…T16-06-13-tap_B_U5_U6_U7_A13` |
| Hands off straight after B | 1 | **542** (7 + 534 + 1), steady from the first pass: the tapping left it in the bad state | — | `step4d-…T16-10-05-1M_hands_off_after_tap` |
| **512 KB cart** in the same slot, hands off | 1 | 0 | — | `step4d-…T16-12-03-512K_hands_off` |
| **512 KB cart, tapped as in B** (chips and edge, harder as it went) | 1 | **0 in every pass**: the slot and the ACE stand the same knocks, so the intermittent is on the 1 MB cart | — | `step4d-…T16-13-37-512K_tapped` |
| **KIM** (VCS Main Board, Backplane Helper, COB Serial Card), BIOS 1.6, **2 MHz can**, no cart: `romreads` ×4, cold to warm (16:18–16:38 UTC) | 2 | **34, 53, 42, 54**, at pages `$F3` and `$F1` only; every bad read came from the page with A10 set (`$F7xx`, `$F5xx`): D2 of the pointer byte read as 1 | — | `romreads-…T16-18-24` to `…T16-33-04-KIM_2MHz_bios16_run4` |
| **1 MB cart on the Flash Helper**, after the owner's second reflow of U5–U7 and the flash chips and another clean: `6502-flash verify` against `CartReads-1M.crt`, 2 hands off, 4 while tapped | — | every completed verify matched byte for byte (5 of 6); 2 stopped with `READ_PAGE: no reply` about 43 and 50 s into a 50-s read, one hands off, one tapped; cause not known | — | `logs/helper-tap-1636.log` |
| **ACE, the reflowed 1 MB cart**, hands off, after a reset (the ACE had been off about 30 minutes while the KIM ran) | 1 | **2,247** (829 + 601 + 817): the reflow didn't fix it | — | `step4d-2026-11-10T16-43-21-reflowed_1M_hands_off` |

## The plan

No scope is needed. The owner powers on and moves cards and switches. An agent drives the ACE over serial with `acectl`
and a host script.

### Before the bench (agent, at the desk)

- **A loader cart image**, in 1 MB and 512 KB builds. Its fixed bank runs `KernalInit` (`$A078`) and sets the serial
  console. It then takes a program into `$0800` with `XModemLoad` (`$A054`), calls it, and waits for the next one. The
  cart is flashed once, and every test after that arrives over serial.
- **A fingerprint in the image**, so a wrong value says where it came from:
  - No flash byte is `$FF`.
  - Every unused byte of bank 63 holds its own page number (`$E2`–`$FE`).
  - The window banks hold random data from `$00`–`$DF`.

  A failing read that returns `$E0` or more names the fixed-bank page it was read from. A failing read that returns
  `$FF` didn't come from the flash.
- **Test programs** that count mismatches for each condition. For every failure they print the wrong value, a third
  read, and the byte at the same address with A13 flipped. Each program also runs the reference condition in the same
  run: `ReadModes`' `(zp),y` reads of `$CF` and `$D7`. That way a change caused by the ACE warming up isn't mistaken for
  an effect. At the logged rate (1.2 per 10,000 reads of `$CFxx`), a million reads, about 10 seconds' worth, give about
  120 failures. A condition counts as clean only after three times as many reads as gave about 100 failures in the
  reference.
- **A host script** that sends each program, saves its output as JSON, and writes a summary table.

### At the bench

Before each session, warm the ACE up for 20 minutes, because the failure rate grew as it warmed. Note what is fitted in
the `BUS` slot (J18).

1. **No cart: `(zp),y` reads of the ACE's own ROM.** This runs under BIOS 2.x with `acectl run`, so it needs only the
   serial cable. The ROM has real data at `$CF00`–`$CFFF` and `$D700`–`$D7FF` (BASIC). The pages with A13 flipped hold
   something different: `$EFxx` is code, and `$F7xx` is all `$00`.
   - Failures at `$CFxx` and `$D7xx` that return the `$EFxx` and `$F7xx` bytes mean H1 holds without the cart, and the
     cart is cleared.
   - No failures means the cart's presence is needed. Go on to step 3.
2. **The ACE's open bus.** With the CF card out, or SW69 position 4 open, read `$8C00`–`$8FFF` with `lda abs` and with
   `lda (zp),y`. The expected value is `$8C`, the last byte on the bus. If it reads `$FF`, H3 stays alive.
3. **The loader cart in: reproduce the failures and read the fingerprint.** Flash the 1 MB cart with the loader image on
   the Helper, then run the reference. If the reference doesn't fail at all, stop and compare with the archived
   `ReadModes` run before changing anything.
   - If the failing reads return `$EF` and `$F7`, the cart was asked for an address with A13 set. That is H1 or H2, and
     it rules out H3 and H4.
   - If they return `$FF`, the value didn't come from the flash: H3, or another chip driving the bus.
   - If they return `$CF` and `$D7`, nothing drove the bus, and it held the pointer byte. The cart's `OEB` or chip
     enable came late.
4. **Where the address byte comes from.** The same `lda abs,y` and `cmp abs,y` pair is copied into RAM at chosen
   addresses. The operand bytes are then read from RAM, and only the change of address differs:

   | Code at | Lines that rise into `$CFxx` | Lines that rise into `$D7xx` |
   |---|---|---|
   | zero page (`$00Cx`) | A8–A11, A14, A15 | A8–A10, A12, A14, A15 |
   | `$0Fxx` / `$17xx` | A14, A15 | A14, A15 |
   | `$40xx` | A8–A11, A15 | A8–A10, A12, A15 |
   | the cart's fixed bank (as in `ReadModes`) | A8–A11 (A13 falls) | A8–A10, A12 (A13 falls) |

   - If `$0Fxx` fails and `$40xx` doesn't, the cause follows A14 rising: H2 or H4. Step 5 tells those two apart.
   - If `$40xx` fails and `$0Fxx` doesn't, the cause follows how many lines switch at once, and an operand byte read
     from RAM is enough: H1.
   - If both fail, an address byte read from RAM is enough: H1.
   - If only the zero-page copy fails, the cause is something specific to zero page.
5. **SW69 (IO ENABLE).** Open position 4 (`/$8C00`, the CF card) and run, then close it. Open position 6 (`/$9400`,
   the VIA) and run. An open position holds that device's select high through its 1k pull-up. The keyboard is dead while
   position 6 is open, but serial still works. H4 predicts that the matching page's failures stop. No other hypothesis
   predicts a change.
6. **One swap at a time**, each run with the reference:
   - the CF card out;
   - U19 and U20 exchanged (both are SN74HC138N, and both are socketed);
   - U7, the 62256, replaced with another;
   - the 512 KB cart, with the 512 KB loader build, in place of the 1 MB cart;
   - the 1 MB cart's fingers cleaned with IPA and the cart reseated.
7. **Only if the cart is still implicated:** look at the 1 MB cart's `A13` net under the microscope (finger 12; U5 pins
   2 and 13; U6 pins 2, 5, 10 and 13; U7 pins 2 and 5), and try the cart in another machine with a cart slot.
8. **If H1 holds, prove it by changing one thing.** Fit a small ceramic capacitor (about 100 pF) from D5 to GND at the
   `BUS` connector (J18 pin 27 to pin 1), and run the reference again. If a disturbance on D5 while the bus is let go is
   the cause, the failures drop. If it isn't, nothing changes.

Optional, once the cause is narrowed: warm one area at a time with a hair dryer (the cart, U7, U1) while the reference
runs.

*Done when* these steps' results name the cause of the `$FF` reads, and the logs and the summary are in `archive/`.
`PLAN.md` P11 and P2.2 step 3 must say what was found. If the cause is H1, the KIM Board and the COB are also checked for
the same read timing, under the consistency rule in `CLAUDE.md`.

## Not covered here

The BankedDemo input faults (each serial byte arriving twice, and the keyboard dead) aren't explained by an error in one
read in 10,000, because every byte arrives twice. They stay in P11 as their own item.
