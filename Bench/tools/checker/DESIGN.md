# The build-up checker: design, as built (version BU2, 2026-11-24)

This is the program `BUILDUP.md` calls *the checker*: one 6502 program, run unchanged at every step. It is written to
the requirements in `BUILDUP.md` (*The checker*), not to any theory of the fault. The files:

- `checker.asm`: the program;
- `pads.py`: builds `build/pads.inc` from the pinned BIOS image: FLOW-ROM's landing pads, the S-box for the RAM
  pattern, and two addresses the proof builds use;
- `../bu.mjs`: the host tool. It builds the program, runs the oracle and the proof, runs the checker on the ACE,
  checks each run, and closes each step.

BU1 was reviewed on 2026-11-24 by an agent that hadn't seen the theories. The review found nine defects and a list of
lesser points. BU2 is the rewrite that fixes them; *What changed from BU1* lists each fix. The same agent then
reviewed BU2. It found the program sound, but three defects in how `bu.mjs` judged a run, and some lesser points.
A focused re-check of those fixes found one more bug in the checker (IO_MODE restored from the wrong byte) and two in
`bu.mjs`. A final check found the fixes right, and three gaps in the freeze lock, fixed before freezing. *What the
second review found* lists each and its fix.

## Where it runs

**Loading.** The checker is a `.prg` with a BASIC stub (`10 SYS 2060`). It loads into `$0800` and starts at
`$080C`.
- On every step but 10, it is loaded with BASIC's `LOAD` over XMODEM and started with `RUN`.
- At step 10, the loader cart (`CartReads-1M.crt`) takes it over XMODEM and calls `$080C`.

**Memory.**

| Range | Use |
|---|---|
| `$0800`–`$27FF` | The program (6,288 bytes in BU2) |
| `$2800`–`$379F` | The mismatch records, 400 of 10 bytes |
| `$3800`–`$38FF` | Zero page, saved at the start and put back at the end |
| `$3900`–`$3AFF` | Variables, cleared at the start |
| `$3B00`–`$3C00` | FLOW-ROM's `JMP (a,X)` table |
| `$4000`–`$7FFF` | The RAM pattern. Sections 3 and 5 read `$4000`–`$5FFF`; RMW and WRITE use `$6000`–`$7FFF` |

- It never touches `$0200`–`$07FF`, where the BIOS keeps its buffers, except for two vectors (below).
- Zero page `$F0`–`$FF` is the checker's own. Pointers and targets chosen at random go in `$02`–`$EE`.

**The RAM pattern.** Each byte of `$4000`–`$7FFF` holds `Sbox[offset ^ Sbox[page]] ^ K`. `Sbox` is the AES S-box,
and `K` is the seed's low byte XOR `$A5`.
- The pattern isn't linear. So a read from the wrong address and a read with a wrong data bit give different values,
  and the host can tell them apart. With BU1's pattern (`page ^ offset ^ K`) it couldn't.
- RMW and WRITE put each target back to its pattern byte after checking it. So `$6000`–`$7FFF` holds the pattern
  too, and a read sent `$2000` astray from `$4000`–`$5FFF` can be decoded.
- `pads.py` and `bu.mjs` each build the S-box from its definition. `bu.mjs` refuses to build if the two tables
  differ.

**Interrupts and vectors.**
- Interrupts are off for the whole run (`SEI`), and the host sends nothing while it runs.
- The checker points `BRK_PTR` (`$0302`) and `NMI_PTR` (`$0304`) at its own handlers for the run, and puts the
  BIOS's back at the end.
  - **A BRK** reaches the checker through the Kernal's IRQ handler. The handler prints an `X` line with the section,
    the pass and the BRK's address, then stops the CPU (`STP`). The owner resets the ACE.
  - **An NMI** is counted and returned from. None is expected: the ATmega's NMI is compiled out of its firmware.
- It sets `IO_MODE` (`$0306`) to mirror the console to serial for the run, and puts it back at the end. Whatever the
  BIOS or BASIC prints after a crash then reaches the host, with video or without, so a crash outside FLOW-ROM is
  judged the same at every step. A serial console (bit 0 set) stays one; a video console gets bit 1, the mirror.
- The section in progress is kept in `CurSec` for the `X` line: 1–14 inside a section, 0 outside one (the header,
  the pass markers, a progress line or the report).
- After the passes it restores the stack pointer it was called with, zero page and the flags, and returns to BASIC
  or the loader cart. BU1 saved the stack pointer into the variables before clearing them, so it couldn't return.
  The emulator never showed it, because the oracle runs stop at the end mark.

**Run length.** A pass runs every section once, in a fixed order. A run is 2,048 passes with one seed. That gives
section 1 the chances of one full `romreads` run. A pass is about 751,000 cycles, so a run takes about 13 minutes at
2 MHz.

**Seeds.** Run 1 of every step uses seed A (`$ACE1`); run 2 uses seed B (`$5EED`).
- The core sections (1–9) draw from one generator, so their bus traffic is the same at every step.
- Each device section has its own generator. Its values don't depend on which other parts are fitted.

## The sections

The **shape** is a byte read from RAM that becomes the next cycle's address high byte, with that next cycle off RAM.
Every failure so far has had that shape.

| # | Section | What it does, per pass | Chances | Check |
|---|---|---|---|---|
| 1 | ROMREADS | The old `romreads` loop, unchanged: `lda ($3B),y` then `cmp ($3B),y`; pointer low byte `$00`; pages `$C0`–`$FF` | 32,768 | The pair agrees |
| 2 | PTR-ROM | 256 reads in pairs, through a pointer at a seeded zero-page address with a seeded low byte, page and index. `LDA (zp),Y` half the time, `(zp,X)` and `(zp)` a quarter each. The shape. | 512 | The pair agrees; sum |
| 3 | PTR-RAM | The same, 128 times, on pages `$40`–`$5F` | 256 | Each read against the pattern; sum |
| 4 | OPND-ROM | 256 pairs of `LDA abs`, `abs,X` and `abs,Y` whose operand the checker writes into its own code: the operand's high byte comes from RAM. The shape. | 512 | The pair agrees; sum |
| 5 | OPND-RAM | The same, 128 times, on pages `$40`–`$5F` | 256 | Against the pattern; sum |
| 6 | RMW | 128 of INC, DEC, ASL, LSR, ROL, ROR, TSB and TRB, on zero page and absolute. An operation that wouldn't change its target (a TSB of bits already set, a shift of 0) is drawn again, so a lost one always shows. | 128 | The computed result; sum |
| 7 | WRITE | 128 stores in all 18 modes of STA, STX, STY and STZ, each read back. The complement of the value goes in first, so a lost store reads back with every bit wrong. | 128 | The stored value; sum |
| 8 | STACK | 8 rounds of 16 values through PHA, PHX and PHY and their pulls, then PHP/PLP and JSR/RTS | 144 | The values pushed; sum |
| 9 | FLOW-ROM | 64 transfers into an RTS byte in ROM: RTS, RTI, `JMP (ind)`, JSR and `JMP (a,X)`, the target's high byte from RAM. A, X, Y, C and the flags are seeded going in, and A, X, Y, P and S are checked when it comes back. The shape in program flow. | 64 | It comes back, with every register as it went |
| 10 | VIA | 16 writes and reads of the T1 latches | 16 | The value written |
| 11 | RTC | 16 bytes of the clock's memory written and read, each old value put back | 32 | The value written |
| 12 | CF | 16 writes and reads of the task file (`$8C02`–`$8C05`), once BSY is clear | 16 | The value written |
| 13 | VDP | 16 bytes of VRAM `$2000`–`$2FFF` through port B | 16 | The value written |
| 14 | BANK | 16 bytes of window 0 (`$8000`–`$83FF`) in banks `$F0`–`$FF`. Window 1 isn't tested. | 16 | The value written |

- **Order:** 1–8, then 10–14 for each part the BIOS found, then a `*`, FLOW-ROM, and a `.`. A misread in FLOW-ROM can
  crash the machine, so it goes last.
- **The sum** is a 16-bit Fletcher sum per section over the whole run: two 8-bit sums, A of the values read and B of
  A. Any single wrong value changes A, so a fault that hits both reads of a pair alike still shows.
- **FLOW-ROM's pads** come from the pinned BIOS. Pages `$A1`–`$EE` have RTS bytes, so a 0 read as 1 can happen on
  any of D0–D6 of a pad's high byte.
  - The checker sums `$C000`–`$FFFF` twice at the start. It uses every pad only if both sums are the BIOS's.
  - Otherwise it uses the Kernal's pads (`$A1`–`$B4`), as at step 10, where the cart answers `$C000`–`$FFFF`. There
    D5 can't be tested, since every Kernal page has it set.

## What it prints

Everything goes straight to the ACIA. Every line ends `~hh`, the 8-bit sum of the line's bytes before the `~`, so the
host can tell a damaged line. The pass markers `*` and `.` stand between lines and aren't summed.

| Line | Meaning |
|---|---|
| `CHECKER BU2` | The banner |
| `S ssss H hh Q qqqq` | The seed, the hardware the BIOS found (`HW_PRESENT`), the passes |
| `K0 kkkk` | The 16-bit sum of the whole program as loaded, `$0800` to its end, before anything runs. It equals the `.prg` file's own byte sum. |
| `M aaaa cccc aaaa cccc t` | The sums of `$A000`–`$BFFF` and `$C000`–`$FFFF`, read twice; `t` is the pads used, `A` or `K` |
| `P pppp tttttttt` | Every 128 passes: the passes done and the mismatches so far |
| `*` `.` | One each per pass, either side of FLOW-ROM |
| `C ss cccccccc ffffffff bbaa` | Per section: chances, mismatches, the sum |
| `F nnnn` | Times the CF card wasn't ready for section 12 |
| `N nnnn` | NMIs taken |
| `R ss pppp aaaa v1 v2 v3 bb oo` | Per mismatch, up to 400: the section, the pass, the address, three values, a byte before and the opcode (fields by section in `checker.asm`, at `Record`) |
| `K1 kkkk` | The same sum as K0, at the end. The patched operands have changed by then, so it is compared with the oracle's K1. |
| `T tttttttt` | Total mismatches |
| `!` | The end mark |
| `X ss pppp aaaa` | Instead of the rest, after a BRK: the section, the pass and the BRK's address |

**Output and the fault's shape.** The poll of the ACIA's status is itself the shape: `LDA abs` from RAM code, then a
read of IO. BU1 polled about 116 times a character.
- BU2 waits about 2,300 cycles before each character, in a loop that touches only RAM. The last character has gone
  by then, so the poll reads TDRE once a character.
- A character the fault damages anyway shows as a damaged line. The run then fails, and the failure is reported as
  damaged output.

## The oracle

`node bu.mjs oracle` runs both builds in AC6502-EMULATOR with the BIOS image pinned by its hash (md5 `4f3e45bd…`) and
every part fitted. It also runs each one with the cart pinned by its hash (md5 `860f26f8…`), loading the checker
through the loader cart over XMODEM, as on the bench. The cart runs use the emulator's own host in-process, because
its command line turns LF into CR on the way in.

What a run is checked against:
- **Every section:** the chances and sum of the run without the cart. A device section's values are its own, so they
  are the same whichever other parts are in.
- **At step 10:** sections 1–9 and K1 come from the cart run instead. The cart changes what the ROM sections read,
  and which pads FLOW-ROM uses.
- **The M line:** against the pinned images, with the cart's bank 0 at `$C000` and its fixed bank at `$E000`.
- **The records:** decoded against the same images and the pattern.

## Checking a run

`bu.mjs` decides every run by the rules in `BUILDUP.md` (*Decision rules*), in this order.

1. **Does the run count?** It is *invalid*, and repeated, if:
   - the banner, `S` or `K0` line is missing or damaged;
   - the seed, passes or K0 aren't the build's;
   - the hardware the BIOS found isn't the step's;
   - the ROM sums are exactly the other configuration's: the cart's with no cart expected, or the reverse.
2. **Once the program is confirmed, anything wrong is the machine's, and the run *fails*:**
   - a mismatch;
   - a sum or chance count that isn't the oracle's;
   - K1 − K0 not the oracle's (the program changed during the run);
   - ROM sums that aren't the image's, whether they differ between the two readings or not (U8 and the cart are
     verified with the programmer before they're used, so wrong sums are a read fault);
   - a damaged, unexpected or repeated line;
   - wrong pass markers or progress lines, or a `T` that doesn't match them;
   - a crash.

   Every failure has a kind: *device* (sections 10–14), *output*, or *core* (everything else).
   - **Output:** a line that lost or changed some of the checker's own characters on its way to the Mac, while
     every count, sum and check that did arrive matched.
   - **Core, not output:** a line holding a byte the checker never sends, or a well-formed line it never prints.
     Something else ran: in the sweep, a FLOW-ROM misread whose Kernal code sent an XOFF.

   A run whose failures are all output is flagged `output_only`, and `close` asks for it to be repeated once before
   it decides the step (`BUILDUP.md`, *Decision rules*).
3. **A run has completed** when its end mark arrives, or when every pass's markers and the `T` and `K1` lines have
   arrived but the end mark was damaged. A damaged `T`, `K1`, `F`, `N` or `C` line in a completed run is damaged
   output, not a stop.
4. **A run that stops** is classified by the `X` line and the markers:

   | What the run left | Outcome |
   |---|---|
   | An `X` line | **Fails:** a crash, at the BRK's address, in the section it names |
   | One more `*` than `.` | **Fails:** a crash in FLOW-ROM, whatever follows |
   | As many `*` as `.`, then the BIOS or loader banner | **Invalid:** the ACE reset outside FLOW-ROM, unless something failed before it |
   | As many `*` as `.`, then bytes the checker never sends | **Fails:** a crash outside FLOW-ROM |
   | As many `*` as `.`, then nothing, or a line cut off | **Invalid:** a stop outside FLOW-ROM, unless something failed before it |
   | Any other count | **Fails:** a crash; the markers are garbled |

   A stop that can't be told from the host's side stopping is invalid only if nothing had failed before it.
   - A progress line with mismatches, a damaged line, or wrong ROM sums before the stop make it a failure instead.
   - The stop's failure takes the kind of what failed before it, so a stop after damaged output alone is still only
     damaged output.
   - **A run the host stopped** (Ctrl-C, or the 45-minute deadline) less than 2 seconds after the checker's last
     progress is a stop of this kind, whatever its markers say. The markers then show where the run was cut, not
     where it crashed. Stopped later than that, after the checker had gone quiet, it is judged by its markers as
     usual.
   - **Mismatches reported anywhere** (by `T`, a progress line, the records, or a `C` line) are a core failure,
     whatever else was damaged. A damaged `C` line can't hide its section's mismatches behind the repeat rule.
   Damaged lines after the last good line or marker are part of how the run ended (a crash's bytes, a reset's
   banner), so the tail accounts for them, not the count of damaged output.

   The end mark ends the run; what follows it isn't the checker's. A second banner ends the run too, and fails it.
   The checker only starts again if a crash ran into BASIC and BASIC ran old input, as the emulator showed in the
   sweep. Of each line the checker prints once, the first counts, `C` lines included.

5. **Core and devices** are reported apart. Sections 10–14 are the devices; everything else, including damaged
   output, is core.
6. **Each record is decoded** against the images:
   - which reads were wrong;
   - the bits, as `D5 0 read as 1` and the like;
   - every single address bit that would explain the value, as `A13 0 read as 1 ($64FE holds $3E)`;
   - for a store, whether it was lost;
   - for FLOW-ROM, which registers came back wrong.

   A single wrong bit is reported as data, with any address that also fits. Several wrong bits with an address that
   fits are reported as an address error. Anything else is unexplained.

NMIs and a CF card that wasn't ready are reported as notes. They don't decide the run.

## The runner

`node bu.mjs run STEP A|B` loads the checker (BASIC's `LOAD`, or the loader cart at step 10) and watches the run:
- it appends every byte to `raw.txt` as it arrives, and never clears its buffer after the upload;
- it times silence on the checker's progress, the pass markers and good lines, not on bytes. The loader cart's NAKs
  and prompt, and BASIC's `OK`, aren't the checker running. After 30 seconds with no progress, or 45 minutes in all,
  it stops and judges what came;
- Ctrl-C stops the run and still checks and saves it, telling `check` how long after the checker's last progress
  it was stopped (twice quits at once). Ctrl-C during the upload stops before `RUN` is typed, so the ACE stays at
  BASIC;
- it runs `caffeinate`, so the Mac can't sleep mid-run.

`node bu.mjs check FILE STEP A|B --save` judges a saved `raw.txt` and writes its `summary.json`, for a run that ended
some other way. `node bu.mjs close STEP --start V --end V` applies the step's rules and adds its row to `STEPS.md`.
It looks only at the runs since the step was last closed, and a repeated output-only run stays in its record and its
row.

Each run's folder also gets `progress.json`, kept up as the run goes: the checker's last progress, and when and how
the host stopped the run (Ctrl-C, a closed terminal, a terminate signal, or the deadline). `check --save` reads it,
so a run the host cut is judged as cut even when `run` couldn't save it. Each summary records the program's and
`bu.mjs`'s hashes and the freeze it ran under.

Every build also checks the checker's variable map: no two variables may share a byte. The re-check found `IoSave`
sharing a byte with `PadM1`, which no oracle or proof run could show, since they all stop at the end mark.

## Freezing

`node bu.mjs freeze` writes `checker/build/FROZEN.json`, holding the SHA-256 of every file a verdict depends on:
- the two programs, `BUILD.json`, `checker.asm`, `pads.py`, `bu.mjs` itself (the rules live there), and the serial
  library `run` drives the ACE with;
- the four oracle files, `PROOF.json` and `SWEEP.json`;
- the BIOS and cart images.

It keeps a copy of each in `checker/build/frozen/`, and prints `BUILDUP.md`'s *Frozen* section. It refuses to freeze
if:
- the sources changed after the build;
- a program isn't the one built;
- the proof has a failing case, or wasn't made by the current `checker.asm` and `bu.mjs`;
- the sweep wasn't made from the current `checker.asm`;
- an oracle isn't this build's.

Once frozen:
- `run`, `check --save` and `close` refuse to work if any frozen file has changed; the copy can be put back;
- `build`, `oracle`, `prove` and `sweep` refuse to run at all, since each would rewrite a frozen file;
- `close` counts only runs made after the freeze, by the frozen program and `bu.mjs`. A run before the freeze is a
  trial, and `close` refuses before the freeze altogether.

A change after the freeze is an amendment (`BUILDUP.md`), with a new freeze.

## Proving it

`node bu.mjs prove` builds 16-pass programs, each with one injected fault (`INJECT=n`), and runs each in the emulator.
A case passes only if the host's verdict is right, the fault is classified right, and nothing else differs from the
clean run. Result on 2026-11-24: **67 of 67.**

| Inject | The fault | Must come out as |
|---|---|---|
| 1 | D5 flipped in one PTR-ROM first read | One record in section 2, first read only, D5 |
| 2 | D4 stuck high on PTR-RAM first reads for a pass | Section 3 only, every record `D4 0 read as 1` |
| 3 | A13 wrong on one OPND-ROM first read | One record in section 4 with A13 among the addresses that fit |
| 4 | One WRITE store skipped | One record in section 7: a lost write |
| 5 | D5 flipped in one ROMREADS read | One record in section 1, D5 |
| 6 | Both reads of one PTR-ROM pair flipped alike | No records; section 2's sum differs |
| 7 | D2 flipped in one OPND-RAM first read | One record in section 5, D2 |
| 8 | One RMW operation skipped | One record in section 6: lost |
| 9 | One pulled STACK value flipped | One record in section 8 |
| 10 | A FLOW-ROM pad that runs INX and comes back | One record in section 9: X wrong (with and without video) |
| 11 | A FLOW-ROM pad on a BRK | A crash in FLOW-ROM at that address (with and without video) |
| 12 | A BRK in PTR-RAM | A crash in section 3 (with and without video) |
| 13, 14 | One VIA or BANK read flipped | That device section only; core clean; the bank decoded |
| 15, 16 | A report character changed, or lost, on the wire | One damaged line |
| 17 | The first ROM sum off by one | Fails: the two readings differ |
| 18 | A code byte changed after the last pass | Fails: K1 |
| 19 | One chance too many in section 4 | Fails: chances |
| 20 | The CPU stops in FLOW-ROM | A crash in FLOW-ROM, no BRK (with and without video) |
| 21 | The CPU stops in OPND-RAM | Invalid: stopped outside FLOW-ROM (with and without video) |
| 22 | PTR-RAM's pointer high byte read with D5 0 read as 1, once | One record: `address A13 0 read as 1` |
| 23 | OPND-RAM's operand high byte read with D4 0 read as 1, once | One record: `address A12 0 read as 1` |
| 24 | A jump into BASIC (`$C000`) in RMW, outside FLOW-ROM | Fails: a crash outside FLOW-ROM, with BASIC's `OK` on serial (with and without video) |
| 25, 26, 27 | One RTC, CF or VDP read flipped | That device section only; core clean |
| 1, 3 again | Through the loader cart, against a clean cart run | One record each; inject 3's address fits only against the cart's bytes |
| 28 | Prints IO_MODE after the end mark, and runs on into BASIC | IO_MODE back to `$01` without video, with BASIC's `OK` on serial; back to `$00` with video |

There are also 26 checks of the host's own rules, on edited copies of the clean output. They cover:
- each kind of stop in the table above;
- a changed seed, hardware or K0; the same wrong ROM sums twice (fails); the cart's sums with no cart (invalid);
- a damaged line, and a `T` without records;
- a damaged `K1` line, `T` line or end mark (each fails as damaged output only), and an XOFF among a finished run's
  markers (fails, and not as output);
- a progress line with mismatches, or a damaged line, then a silent stop (each fails; the second as damaged output
  only);
- three mismatches in section 2 with the `C 02` line intact, and with it damaged (each a core failure);
- Ctrl-C half a second after the last marker (invalid), and five seconds after (a crash in FLOW-ROM);
- a crash that ran into BASIC, which then ran the checker again;
- what follows the end mark on the bench: BASIC's `OK`, or the loader cart's prompt and NAKs. Those must not count
  against the run, and the emulator never shows them, because the oracle runs stop at the end mark.

`node bu.mjs sweep` takes one pass's 64 FLOW-ROM transfers. For each 0 bit of each pad's high byte, it builds a
program that reads that bit as 1 (`INJECT=99`), and runs it with and without video. It records which misreads come
back unnoticed, which come back with a register wrong, and which crash. The result is in `build/SWEEP.json`, with
every run's output beside its program in `build/sweep/`.

Result on 2026-11-24, seed A, 232 misreads (24 of them on D5 and 50 on D4), the same with and without video:

| What the misread did | Without video | With video |
|---|---|---|
| Crashed in FLOW-ROM: fails | 144 | 144 |
| Came back with a register wrong: fails | 73 | 74 |
| Came back, then a later sum went wrong, or it sent a byte the checker never sends: fails | 5 | 4 |
| Came back with nothing wrong: missed | 10 | 10 |
| Invalid, or failing only on damaged output | 0 | 0 |

- **The 10 missed:** six landed straight on another RTS. The other four ran a branch, a store or a ROL before an
  RTS, and left every register as it was. No register check can see those; the data sections are what catch the
  same misread in a data read.
- **The two that sent a stray byte** ran Kernal code that put an XOFF or an EOT out of the serial port, and came back
  with every register right. They fail on a line with a byte the checker never sends, which is a core failure, not
  damaged output, so `close` counts them rather than asking for a repeat.
- **The one that differs:** with video in, it came back with a register wrong. Without video, the Kernal code it ran
  sent one byte, an XOFF (`$13`), out of the serial port, and came back with every register right. That byte broke
  the line of pass markers, so the run fails on its markers and a damaged line. It fails either way.

The sweep and the proof bound their runs in CPU cycles, not seconds. An earlier sweep used an 8-second limit, and
under load it cut one run off in the middle of a long report, which counted as a stop. Given the cycles, that run
completes and fails.

## Decided by the owner (2026-11-24)

1. **FLOW-ROM stays,** last in each pass. A crash there counts as a failure of that run. The alternative was to
   leave it out and rely on the data sections.
2. **ROM reads use pair plus sum.** The alternative was a per-read check against a copy of the ROM held in RAM,
   which would have cost 16K of the 24K work area. As built, the sum is a 16-bit Fletcher sum, not the 32-bit CRC
   first drafted (see *What changed*).

## Decided by Claude at the owner's request (2026-11-24)

The owner asked for these calls to be made on validity grounds ("I'm counting on you to design a valid test").

1. **Section 1 stays exactly the old loop, without a sum.** A fault that hits both reads of a pair alike needs two
   rare events in a row, and sections 2 and 4 carry sums for exactly that case. Adding a sum would change the loop,
   and it would no longer be the old test.
2. **Damaged output fails the run,** and is reported as damaged output. The checker was confirmed by K0 before any
   damage, so the damage is the machine's. A one-off serial glitch would show up in the A/B/A.
3. **Step −1 is everything except the cart.** The cart needs the loader, so it is a different way of running the
   checker. It is tested at step 10.
4. **After K0 is confirmed, every discrepancy is a failure, not an invalid run.** The reviewer pointed out that
   calling them invalid would let the worst runs disappear from the count.
5. **A BRK anywhere fails the run, as a crash.** The owner ruled a crash in FLOW-ROM a failure, and a stop elsewhere
   invalid. A BRK report proves the CPU ran code it shouldn't have, so it is a crash, not a stop. A stop elsewhere
   that leaves nothing behind stays invalid, as ruled.
6. **The VCC rule is in two parts** (`BUILDUP.md`, *Decision rules*):
   - the readings at the start and end of a step agree within 0.05 V;
   - every step is within 0.10 V of the base.

   As drafted, the rule was "within 0.05 V of the base", which adding parts may break on its own. The parts draw
   current, and VCC can sag by tens of millivolts. Under that rule, a step could be invalid for its own load.
7. **The RAM pattern is not linear, and RMW and WRITE put it back,** so address errors in RAM can be decoded (above).
8. **A run whose only failure is damaged output is repeated once** (after the second review). A serial glitch on the
   Mac's side looks exactly like it, and at the base it would send the procedure down its expensive branch. A real
   fault shows in the data far more often than in the output, and a repeat that fails in any way fails the step.
9. **With U8 verified, the same wrong ROM sums twice are a failure** (after the second review). Unverified, that case
   had to be "the wrong BIOS" and invalid, which would have hidden a fault that misreads the same way twice.
10. **The console is mirrored to serial for the run** (the second review's defect 2), so a crash into the BIOS or
    BASIC prints where the host can see it, at every step.

## What changed from BU1

The review's defects, and the fix for each:

1. **FLOW-ROM crashes were classified by the BIOS's BREAK text, which only appears without video.** BU2 catches BRK
   itself and classifies by the markers. Injects 10, 11, 12, 20 and 21 prove it with and without video.
2. **FLOW-ROM missed misreads that came back.** It now seeds A, X, Y and C going in, and checks A, X, Y, P and S
   coming back.
3. **The ACIA poll had the fault's shape about 116 times a character.** BU2 waits in RAM before each poll, sums each
   line, and fails a run with a damaged line.
4. **Step 10 had no cart oracle, and the decoder used the BIOS image.** There is now a cart oracle and a decoder view
   with the cart. The cart follows the step's definition, or `--cart` outside the steps.
5. **FLOW-ROM's pads were all on `$A1`–`$B4`, so D5 was never tested, and the page choice favoured `$A0`–`$BF`.**
   The pads now cover `$A1`–`$EE`, and ROM pages are drawn uniformly by rejection.
6. **Validity:**
   - the VCC rule wasn't checked; `close` checks it;
   - problems after K0 made the run invalid; they are failures now;
   - `HW_PRESENT` was re-read every pass; it is copied once.
7. **The proof showed detection, not classification.** Every case now checks the classification, and every section,
   FLOW-ROM, BRK, the output and the host's own rules have a case.
8. **ROMREADS has no sum.** Kept, by decision 1 above.
9. **Only `$A000`–`$BFFF` of the ROM was pinned.** The M line sums all of `$A000`–`$FFFF` twice, against the image.

The lesser points:
- **The lost STZ:** fixed. A lost STZ was invisible when the random value was `$FF`, because the complement stored
  first was then `$00`. The complement is now of the value actually stored.
- **Missing modes:** STY, the zero-page stores, `(zp,X)`, `(zp)` and `JMP (a,X)` are added.
- **Core and devices:** reported apart.
- **The decoder:** it reads all three values, records the bank, and fits address bits.
- **The runner:** it logs as data arrives, has a 45-minute deadline, and ignores the loader's NAKs when timing
  silence.
- **T:** checked against the progress lines.
- **K0:** covers the stub and the patch area.
- **NMI:** counted.

Two more found while rewriting: BU1's return path (above) and BU1's linear RAM pattern.

## What the second review found (2026-11-24)

The program was sound; the defects were in how `bu.mjs` judged a run.

1. **A stop ruled invalid erased failures already seen, and one damaged character in `T` or `K1` made a finished
   run invalid.** Now the end mark is completion, a missing `T` or `K1` is damaged output, and a stop is invalid only
   if nothing failed before it. Host cases cover each.
2. **A crash outside FLOW-ROM was still judged by which console the BIOS used:** with video, BASIC's `OK` went to the
   screen only, and the run came out invalid. The checker now mirrors the console to serial for the run. Inject 24
   proves it with and without video.
3. **At step 10, a crash into the loader cart's loop kept `run` waiting 45 minutes**, because the loader's prompt
   reset the silence timer. And a run stopped with Ctrl-C was never saved. The timer now counts only the checker's
   progress, Ctrl-C saves, and `check --save` writes a summary for a raw file.

The lesser points:
- **Serial glitches fail runs:** `run` keeps the Mac awake, and a run that fails only on damaged output is repeated
  once (decision 8).
- **The ROM-sum check could take a fault for a wrong BIOS:** U8 is verified before step −1 (decision 9).
- **`close` had no base VCC at step −1:** it now says so, and step 0's close reports step −1's against the base.
- **Repeated `C` lines** kept the last copy; now the first.
- **RMW couldn't see a lost operation that leaves its target as it was** (about 2.7% of its chances): those are now
  drawn again.
- **The `X` line's section** stayed 9 after FLOW-ROM and was 0 before the first pass; 0 now means outside a section,
  and the host says so.
- **The wording of `BUILDUP.md`'s spec:**
  - there is no seeded zero-page indexed read, since those have no high byte to take;
  - window 1 isn't tested;
  - in JSR, the byte before is the CPU's own push;
  - the only fetch from ROM after an opcode is an RTS's dummy read.

  The spec now says so.
- **Proof gaps:** injections now cover the RTC, CF and VDP sections, a crash into BASIC, and two faults through the
  cart. Inject 3's check still passes when A7 fits as well as A13: the record can't tell them apart, and the decoder
  lists both.
- **The BIOS's BRK path** turns interrupts on one instruction before `OnBrk` turns them off. That's harmless on a
  correct ACE, and left as it is.

### The re-check

1. **The checker restored IO_MODE from the wrong byte.** `IoSave` shared a byte with `PadM1`, so after every run it
   put the last FLOW-ROM pad's page into IO_MODE. After run B at steps 0–7, BASIC would have printed to a video
   card that isn't there. Results weren't affected. Fixed by giving `IoSave` its own byte. Every build now checks
   that no two variables overlap, and inject 28 checks what the checker leaves behind.
2. **A damaged `C` line could hide its section's mismatches, and the run then counted as output only.** Mismatches
   reported anywhere are now a core failure.
3. **Ctrl-C on a healthy run could count as a crash in FLOW-ROM** (about 1.8% of each pass falls between a `*` and
   its `.`). A stop by the host within 2 seconds of the checker's last progress is now a stop, not a crash.

The lesser points:
- **A stop after damaged output alone** was always a core failure; it now keeps the earlier failures' kind.
- **`close` hid repeated runs, and searched every sitting:** forgiven runs are now in the record and the row, and
  `close` looks only at the runs since the step was last closed.
- **Ctrl-C during the upload didn't abort it:** it now stops before `RUN`.
- **What the repeat rule can still forgive** is now listed under *What it can't see*.

### The final check

The fixes were right and broke nothing. The proof reproduced, and 2,048-pass runs of both seeds returned to BASIC
with its `OK`. Three gaps in the freeze lock, fixed before freezing:
1. **`close` accepted runs from before the freeze, or from another program.** It now counts only runs made after the
   freeze by the frozen program and `bu.mjs`, from the provenance each summary records.
2. **`check --save` ignored the lock.** It now checks it.
3. **Re-running `prove` after the freeze would have locked out `run` and `close` for good** (it rewrites
   `PROOF.json`), with nothing to restore from. The generating commands now refuse once frozen, and `freeze` keeps a
   copy of every frozen file.

The lesser points: the serial library and `BUILD.json` are hashed too, and `progress.json` gives `check --save` the
host's stop. A scratch copy of the tree was frozen to test the lock: 14 of 14 cases.

## What it can't see

- **A fault that hits both reads of a ROMREADS pair alike.** Section 1 has no sum (decision 1).
- **A FLOW-ROM misread that lands on another RTS and leaves every register as it was.** `SWEEP.json` counts these.
- **With the cart in, D5 in FLOW-ROM.** The Kernal's pages all have D5 set.
- **Two wrong values that cancel in a section's sum.** Possible in principle, but it needs two faults in the same
  section in the same run, and every mismatch the pair or the pattern sees is recorded anyway.
- **Window 1 of the banked RAM, and zero-page indexed reads.** Neither is tested, and neither has the shape.
- **What the repeat rule can forgive.** A run whose only failure is damaged output is repeated once, and a clean
  repeat stands. So these are forgiven when the repeat is clean:
  - a FLOW-ROM misread whose stray code sends only characters the checker itself uses;
  - a damaged `M` line, which hides a misread confined to that run's ROM sums;
  - a damaged `K1` line, which drops that run's check that the program didn't change.

  Each needs the fault and a damaged line in the same run, and a clean repeat after it.
- **Which cycle went wrong.** That needs the scope, in the later procedure (`BUILDUP.md`, question 5).
