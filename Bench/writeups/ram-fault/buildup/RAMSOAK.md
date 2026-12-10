> **Archived 2026-11-28.** Never run. Its ROM's source and proof are in AC6502-ACE `Bench/tools/ramsoak/`, and the soak is among the tests kept for later in `Bench/ALLIANCE-RAM.md`.
# RAMSOAK: the Alliance RAM on its own at 2 MHz, with no host

**Status: set aside (owner, 2026-11-28), with every other RAM test plan.** The ACE now runs the 74HC00 and the Hitachi
(PLAN.md, *Standing rulings*). The investigation goes on only if the 2026-11-28 review of the theories gives solid new
ways to test. Before that: **a plan for the owner to rule on, 2026-11-26.** Its two ROMs are built and proven in the emulator
(`ramsoak/PROOF.md`, 16 of 16 cases, 2026-11-26); nothing has been burned or changed on the bench. It runs
after the VCC sweep closes (A20, with A22's A/B/A). Once approved, BUILDUP.md gets a dated amendment pointing here;
this plan doesn't write it.

## Why

The build-up found the fault on every machine with the Alliance AS6C62256 in U7 that was run often enough, down to 0X,
the base with the Alliance alone (A19, A20). The Hitachi HM62256LP-70 was clean in 6 runs of 6 where the Alliance
failed every run (A21). Every one of those runs also had the Mac, the FTDI cable, U4, BIOS 2.2.0, BASIC, XMODEM and
the frozen checker in the loop. This soak takes them all out: a ROM in U8 tests the RAM unattended and shows every miss
on a VGA monitor through the PICO9918 PRO (U3). The owner's question: can the Alliance, on the smallest machine at
2 MHz, show a miss with nothing else running?

Unchanged from *Fixed for every step*: the board, U14 (the `54AG5VM G4`), J1 at 2 MHz, SW69 all closed, U7 pin 22
inspected at every swap, the power off for every change, nothing touched during a soak.

## The machine

### The changes, power off, in this order

The sweep leaves 0CFR on the bench supply (A20): the base (with U4, U10, Y1 and the BIOS chip in U8), U18, the CF
adapter and card, the 1 MB cart in J17, and the FTDI cable in J12.

**S1's machine (P1, the positive control):**
1. Supply off; the supply as decision 9 says.
2. The FTDI cable out of J12 (decision 1).
3. The 1 MB cart out of J17.
4. U4 out; U10 out (decision 2). Y1 stays.
5. The BIOS chip out of U8, labelled and stored; the soak EEPROM in (decision 4).
6. U20, the 74HC138, in (check below).
7. U3 in on its socket stack, with the BAT85 for `/INT` (BOM.md build note: pin 16 to `IRQB`, cathode toward the
   card).
8. The VGA cable from U3 to the monitor; the monitor on.

**The target machine (S2–S4),** from S1's: U18, the CF card and the CF adapter out (decision 3). That leaves U1, U7,
U8 (the soak ROM), X1, U5, U11, U14, U16, U19, U17 with the RAM Patch, U20, U3 with its stack, the J18 reset parts,
and Y1 (soldered; inert without U4).

### Before each new configuration's first power-on

- **U20:** its notch matches the socket's. Then, on continuity, the chip's own pin 16 reads 0 Ω to TP1 and its pin 8
  to TP2. Turned 180°, pin 16 sits in socket hole 8, on GND (netlist), so this tells the two apart (A12).
- **U3:** pin 1 at the socket's pin-1 end; the BAT85 stack in place.
- **U8:** the soak EEPROM, by its label.
- J1's shunt on the 2 MHz pins; nothing loose on the board.
- On the bench supply, the current limit about 0.3 A above the draw (A17). U3's draw isn't on record yet.

**First power-on:** on the target, press J18 after every power-on (with U18 and U6 out, nothing resets the CPU at
power-on); in S1, U18 does it (A20). Within 10 s, read VCC at TP1–TP2. Below 5.05 V on the brick, or 0.10 V below the set level on the bench
supply, power off at once: a reversed U20 pulled VCC to 4.93 V (A12).

## The ROM

### The image

32 KB for an AT28C256, built with ca65 and ld65 as the BIOS is (AC6502-BIOS `Makefile`, `BIOS.cfg`). The CPU sees U8 at
`$A000`–`$FFFF`; the image's first 8 KB sit under IO and are filled with `$00`, as `BIOS.cfg` does.

| CPU range | Contents |
|---|---|
| `$A000`–`$A0FF` | `$00` (BRK): BASIC calls the Kernal's jump table here (`Kernal.asm`), so a wild run into the BASIC bytes ends at a BRK |
| `$A100`–`$BFFF` | The soak: code, the RAM kernel's master copy, constants; unused bytes `$00` |
| `$C000`–`$FFF9` | BIOS 2.2.0's bytes, from the pinned `checker/build/bios-2.2.0.bin` (decision 7): what section 1 read on 0X. **A data table, never executed:** the vectors point only into `$A100`–`$BFFF`, and nothing jumps here. No BIOS code runs in the soak |
| `$FFFA`–`$FFFF` | The soak's vectors |

Everything the soak runs or reads, except ROMREADS's targets, is in `$A000`–`$BFFF`, so the same EEPROM also runs
under a cart whose vectors point into it (control P2). U8's `/WE` is on VCC (netlist): nothing the CPU does can change
the EEPROM.

### Start-up

1. `SEI`, `CLD`, stack at `$01FF`. Interrupts stay off for good.
2. Wait about half a second in a loop that touches no RAM. U3's `/RESET` is on `RESB` (U3 pin 34), so the card resets
   with the CPU. *Inference:* its time to come out of reset isn't documented.
3. **The VDP:** registers 0–6 as BIOS 1.6 wrote them (`$00 $D0 $00 $00 $01 $00 $00`, AC6502-PICOVDP `SPEC.md` §15),
   register 7 for white on black: 40 × 24 text, IRQ off, names at `$0000`, patterns at `$0800`. BIOS 1.6 runs on the
   card unchanged (AC6502-PICOVDP `README.md`, *Status*). No font upload: the card writes its 6 × 8 font to `$0800` at
   power-on and every reset (`SPEC.md` §7, §15); checked in AC6502-EMULATOR 3.7.1 with a bare ROM making these writes.
   The name table is cleared, since the rest of VRAM is undefined after reset (§15).
4. Sum `$A000`–`$FFFF` twice through a zero-page pointer and show both. Sums that differ are a miss (RS).
5. **Boot RAM check:** fill `$0200`–`$7FFF` with a pattern, read it back, then the complement. A difference is a
   miss (BT). Then copy the kernel into RAM.

### One pass

The tests run from the kernel in RAM, so their opcode and operand fetches hit U7, as the checker's did. The control
code, the screen and the miss handlers run from ROM.

1. **Code check:** compare the kernel with its master copy (a difference is a miss, CD), then copy it again.
2. **ROMREADS:** the checker's section 1 byte for byte at its own address, `$09A5`–`$09C0`, with `CurPage` at `$39AE`
   (`checker-A.lst` line 413, the `.prg` loading at `$0800`; seed B's is identical). `lda ($3B),y` then
   `cmp ($3B),y`, pointer low byte `$00`, pages `$C0`–`$FF`: 32,768 pairs. Only `$09C1` (a return) and the miss
   branch's target `$09E3` (a call to the ROM's handler) differ.
3. **ZPREAD:** for each value `$00`–`$FF`, for each of a block of 16 zero-page cells: store it, read it back with
   `lda ($F8)` through a pointer whose high byte is `$00`, compare, and add it to a Fletcher sum by the checker's own
   `AddSum` sequence. The sum is the same every pass and is checked at the pass's end (SM). The block moves each pass,
   so every free cell (`$02`–`$EF`) comes round every 15 passes.
4. **STACK:** every value once, 16 at a time, through `PHA`/`PHX`/`PHY` and the pulls, compared and summed.
5. **Screen:** the pass count up one; the heartbeat turns.

*Estimate until the emulator measures it:* about 450,000 cycles, a quarter of a second, a pass.

### Why these tests, not a plain RAM test

From the `R` lines of every `raw.txt` up to 0cfr505 (at most 400 records a run). Used only to choose the mix, as A20
used rates:
- **ROMREADS:** 9,284 of 9,296 records, on pages `$DB` (4,941), `$D7` (1,724), `$CF` (1,720), `$EB` (898) and `$E3`
  (1), each read as the page with D5 or D4 set. The byte on the bus before each is the pointer's low byte, `$00`.
- **ZPREAD:** 9 of the other 12 are read-backs of a zero-page cell through `lda (PTR)` (8 RMW, 1 WRITE; `checker.asm`
  lines 732 and 898): `$D7`, `$DB` or `$DF` read with D5 set, the cell right on a re-read, `$00` (the pointer's high
  byte) on the bus before. Absolute read-backs, with about as many chances, have none. A pattern, not a finding.
- **The sum:** 0X's only failure was section 8's sum, fitting one `CLC` fetched as `SEC` (STEPS.md, 0X at 14:20). A
  misread like that leaves every stored byte right, so only a sum over code run from RAM catches it.
- **The mix:** on the no-cart machines with U18 (0CFRX, 0CFRXNC), zero-page read-backs gave 5 records in about a
  million chances; ROMREADS gave 31 in about 270 million. So ZPREAD gets about 50 times the checker's zero-page
  read-backs an hour; ROMREADS about one and a half times its rate.
- **Left out, a whole-array pattern test each pass:** the checker's RAM pattern sections have no records (few
  chances, 384 a pass). The boot check covers storage.
- **Left out, RMW instructions:** every RMW record was in the read-back, and the WRITE record shows a plain store
  before it fails too.

### Where the soak keeps its state

- **VRAM, which the Alliance can't change, is the record.** Miss lines are written once. The pass, miss and NMI
  counts are hex digits on screen, raised in place (read back through port A, add one, write).
- **RAM, because the tests need it:** the kernel (checked and recopied every pass), the stack page, the pointers
  (`$3B`/`$3C`, `$F8`/`$F9`), the cells under test, `CurPage`, the sums, a few variables in `$F0`–`$FF`. A misread of
  any of them shows as a miss, a wrong sum or a crash.
- **VDP traffic:** about 30 port accesses a pass for the counters, between tests, never inside a test loop; about 45
  writes after a miss. The card needs no gap between accesses at 2 MHz (AC6502-PICOVDP `README.md`).

### The screen

**Decided by the owner, 2026-11-26: the screen is static.** Nothing scrolls, nothing moves, and no miss line is ever
overwritten. Only the counters change, in place. So a photo at any moment, and above all at the planned end, shows
everything recorded so far, in order.

The layout, 40 × 24 text, with made-up values (the notes on the right aren't on the screen):

```
RAMSOAK 1  SUM 6A1F 6A1F  RAM OK          row 0: the boot checks
PASS 00A3F1  MISS 0019  NMI 00  /         row 1: the counters and the heartbeat
RR 0014 ZP 0003 ST 0000 SM 00 CD 00       row 2: misses by test
0>1  00 00 0E 0A 00 00 00 00   D7..D0     row 3: bits read as 1 that should be 0
1>0  00 00 00 00 00 00 00 00   D7..D0     row 4: bits read as 0 that should be 1
#    T  ADDR EX GT XR BF PASS             row 5: the column heads
0001 RR DB20 29 F1 20 00 0012AB           rows 6-21: the first 16 misses, in order,
0002 ZP 0036 D7 F7 20 00 0013C0             each written once and never changed
LAST 0019 ZP 0041 DB FB 20 00 00A3E0      row 22: the newest miss after the first 16
BRK AT B3F2 P=34                          row 23: written once, only after a crash
```

- **After the first 16 misses,** each further miss adds to the counts in rows 1–4, and rewrites only row 22 (LAST), in
  place. The first 16 rows never change.
- **The bit counts** in rows 3 and 4 are two hex digits per bit, D7 on the left, and stop at `FF`. For an RR miss they
  count the page bit the soak found.

- **Columns:** miss number, test (RR, ZP, ST, SM, CD, RS, BT), address, expected, got, XR, the byte before where it's
  known, pass.
- **XR:** expected XOR got. For RR, the page bit that explains the byte got (the soak tries each single bit), or `--`
  when the `lda` was right and so the `cmp` misread.
- **Heartbeat:** the count's last digit and a turning character. The clock is exact, so the pass count is the time.

### Crashes, BRK and NMI

- **IRQ/BRK:** row 23 shows `BRK` or `IRQ` (the pushed B bit) and the address, then `STP`. Misses on screen stay.
- **NMI:** counted on screen, then returned from. None is expected: with U6 out, `NMIB` has only R3's pull-up.
- **A crash that never reaches a BRK:** the pass count stops.

**It can't see** an opcode misread that changes nothing checked, what a misreading `cmp` read, or which cycle failed.

## Proving the ROM

### In the emulator, before the burn

AC6502-EMULATOR runs the image with `--headless --rom ramsoak.bin --vdp picovdp --console video --freq 2 --empty
ram1,ram2,rtc,storage,serial,via,sound`. With `--debug`, its JSON-RPC (`docs/DEBUG-PROTOCOL.md`) can stop at an
instruction (`bp.set`), write memory (`mem.write`), step one instruction (`exec.step`) and read the screen
(`screen.text`). So the proof injects into the exact image to be burned: write the wrong byte, step over the one
instruction that reads it, write the right byte back. The cell is then right and the read was wrong, as in the
record. The emulator never shows the fault itself (A2), so this proves detection and display only.

Each case is judged from `screen.text` against the clean run, with a PNG kept:
1. Clean, 1,000 passes: MISS 0000, equal sums, `RAM OK`; measures the cycles per pass.
2. ROMREADS `lda` with `$3C` read as `$FB` on page `$DB`: one RR line, XR `20`. The same on `$EB` with D4: XR `10`.
3. The `cmp` read: XR `--`.
4. ZPREAD, `$DB` read as `$FB`: one ZP line, XR `20`, BF `00`.
5. A `CLC` in ZPREAD's sum fetched as `SEC`: one SM line.
6. A pulled stack value (ST); a wrong ROM sum byte at boot (RS); a kernel byte changed between passes (CD).
7. PC to a `$00` byte: row 23 shows the BRK; the emulator reports `stp`.
8. 25 misses: rows 6–21 hold the first 16 unchanged and in order, row 22 holds the 25th, MISS 0019, and the counts
   in rows 2–4 add up to 25. Nothing else on the screen has moved.

The source, proof and image hash go in a new `buildup/ramsoak/`. Nothing in `buildup/checker/` is touched; the BIOS
image is only read.

### On the bench: the problem, honestly

The owner's principle (BUILDUP.md, question 1) is that a test's first run must find the fault. Here that's hard. On
the smallest machine the fault is rare: 0X showed one failure event in four 13-minute runs (A20). And the soak changes
the traffic: control code in ROM, no BIOS, BASIC or serial, ROMREADS alone rather than among eight other sections, no
device sections. So a long clean soak could mean the RAM alone doesn't fail here, or that this ROM doesn't provoke it.

| Control | What | Cost | Weakness |
|---|---|---|---|
| **Negative** | The target with the Hitachi in U7 | One swap, one soak | – |
| **P1** | The target plus U18 and the CF adapter and card, parts of 0CFRX and 0CFRXNC, which failed all four checker runs with no cart | Its machine is on the way to the target; one soak, stopped at the first miss | The soak never selects U18 or the card. A20: their A/B/As also switched their checker sections, so it isn't shown the parts themselves raised the rate |
| **P2** | S1's machine plus the 512 KB cart, flashed with `CartReads-512K.crt` with only its vectors pointing at the soak in U8: 0CFR512's parts (failed both runs, A16), less U4 and with the video | A changed image; the Flash Helper (`READ_PAGE` timeouts) and three matching reads; restoring the cart | ROMREADS then reads the cart, as in the cart runs |
| **P3** | Built in: ROMREADS is section 1 byte for byte | Nothing | 0X never failed in ROMREADS in four runs |
| Not proposed | The frozen checker on the target with U4 back | Two runs | 0X failed one run in four: a clean pair says nothing |

**Recommended:** P1 first, as S1. If it's clean, stop: the owner decides between P2 and the target, knowing a clean
target couldn't then be read.

## The steps and their readings, fixed before any run

Each soak is read as clean or fail; counts are recorded, never compared across a change (A21).
- **Fail:** any miss line, a boot RS or BT miss, or a BRK or IRQ line. The fault can happen on that machine.
- **Clean:** the planned length reached, MISS 0000, no crash line, and the pass count within 2% of the elapsed time
  (a lower count means the machine restarted: invalid). It means "not seen in that soak", no more.
- **Stopped:** the count stuck with no miss or crash line. Not counted; power off and on, start again, log it.
- **VCC:** start and end within 0.05 V (BUILDUP.md's rule), or the soak is repeated.
- **Lengths are fixed before a soak starts.** A clean soak isn't extended; a longer one is a new soak. A failing soak
  may stop once its first miss is photographed.

| Step | Machine | U7 | Length | Expected | Reading |
|---|---|---|---|---|---|
| S1 | P1: target + U18, CF adapter and card | Alliance | To the first miss, or 8 h | Fail | **Fail:** the soak sees the fault with no cart; go to S2. **Clean:** stop; the owner decides P2 or S2 |
| S2 | Target | Alliance | 8 h, or to the first miss | ? | **Fail:** the Alliance misreads on the smallest machine with no host; go to S3. **Clean:** stop and decide |
| S3 | Target | Hitachi | 8 h, in full | Clean | **Clean:** go to S4. **Fail:** the Hitachi isn't clean under the soak; stop and evaluate |
| S4 | Target | Alliance again | As S2 | Fail | **Fail:** the A/B/A holds; the miss follows U7 on the smallest machine. **Clean:** it didn't repeat; stop and evaluate, as in A9 and A14 |

**The owner records each soak** in *Record*, photos in `buildup/logs/ramsoak/`: the machine and any change, U7's
chip, the EEPROM's label; VCC at TP1–TP2 on the 23-163 after the boot screen and at the end (and the bench supply's
display and draw, if used); the UTC times of power-on or J18, any miss, and the end; photos of the boot screen, any
miss, and the end screen; anything touched or seen.

## Decisions for the owner

1. **The FTDI cable:** unplug, or leave in J12 and the Mac. It has never been unplugged in the build-up (STEPS.md,
   *Before step −1*). With U4 out it carries only the Mac's ground (J12 pin 5 and its shell; the other pins reach only
   U10 or nothing). Unplugged, the board's only earth is the VGA cable through the monitor (BUILDUP step 9).
   **Recommended: unplug it.** Taking the Mac out is the point; record it as a change from 0X.
2. **U10 and Y1:** with U4 out, U10's charge pump runs and its driver inputs (pins 5, 18, 19) float, serving nothing.
   BUILDUP.md (*The base*) calls a floating input noise no step should add. Y1 is soldered (BOM.md lists no socket),
   a crystal wired only to U4, so it can't oscillate. **Recommended: U10 out, Y1 as it is.**
3. **The CF adapter:** out of the target, or left empty as in 0X. Empty, it adds only the socket's contacts as stubs
   on the data bus, A0–A2, `RB`, `WB`, `RESB`, `RDY` and `IO4B` (netlist; STEPS.md, the 0X row). **Recommended: out,**
   for the bare machine asked for; in for S1, to hold the card.
4. **The EEPROM:** **recommended, a second AT28C256,** so the verified BIOS chip isn't erased. Program it with
   `minipro -p AT28C256 -w ramsoak.bin` only after the emulator proof passes, then read it until three reads match
   each other and the image, as U8 was checked (STEPS.md); the TL866 sometimes misreads. Re-read the BIOS chip three
   times when it goes back.
5. **Soak lengths:** 8 hours each, or 24 for S2. 0X's one event in about 52 minutes of runs (A20) is the only rate on
   record for the base, and it rests on one event; 8 hours is about nine times that span. **Recommended: 8 hours for
   S2–S4; S1 to the first miss or 8 hours.**
6. **Test patterns:** ROMREADS, ZPREAD with its sum, and STACK; or ROMREADS alone; or all three plus a whole-array
   test each pass. **Recommended: the first.**
7. **`$C000`–`$FFF9`:** **Decided by the owner, 2026-11-26: BIOS 2.2.0's bytes,** so ROMREADS reads what section 1
   read on 0X. They are a data table that is never executed: no BIOS code runs in the soak. (Every checker run so far
   ran BIOS code first, even with the cart: the cart's loader calls `KernalInit`, `cartloader.asm:25`.)
   - **Kept for later, a second soak ROM:** the same image with each byte of `$C000`–`$FFF9` set to its own page
     number (`$C0` throughout `$C000`–`$C0FF`, and so on). It has no BIOS content, any pointer misread always shows,
     and a crash into it runs only compares and branches. Swapping only this table is a clean A/B on whether the data
     on the bus matters, if S2 or S4 fails.
8. **The controls' order:** P1 first, or the target first with controls only if it's clean. **Recommended: P1 first,**
   per the owner's principle; its machine is on the way.
9. **The supply:** **recommended, the brick,** as in every run but the sweep, unless the sweep's result calls for a
   set level. If the bench supply is still connected, use it with its limit for each configuration's first power-on.

## Risks and unknowns

- **U3, U20 and the VGA cable are in every soak machine and in no 0X run.** A miss shows the fault with the video card
  in, not that the card plays no part. The Hitachi leg shows whether the RAM decides it there.
- **The target differs from 0X** by U4, U10, the FTDI cable and the CF adapter as well as the ROM and the video. If S2
  is clean, any of them could matter.
- **The U20 reversal stressed U5, U1 and U19** (A12); the fault was present after it (−1L, and 0X on 2026-11-26).
- **No watchdog:** a hang shows only as a stuck count. If the screen stays blank, press J18; the card's reset timing
  is undocumented.
- **How a run starts is an open question (A22):** `0cfr495`, the first run started seconds after a power-on reset, was
  the first clean run on 0CFR. The soak always starts its tests about a second after a reset, then runs for hours.
  If A22's A/B/A shows the start matters, the owner rules on the soak's start before S1.
- **The sweep may show VCC matters** (`0cfr495` was clean at 4.95 V). The soak runs on the brick, at the build-up's
  usual 5.14–5.19 V, unless the owner rules otherwise (decision 9).
- **With U18 in (S1),** its power-fail trip can reset the machine (A20); the pass-count check catches a restart.
- **A monitor that blanks hides nothing:** the screen is held in VRAM.
- **1 MHz stays untested** (A21), outside the owner's question.

## Record

| Soak | Date | Machine | U7 | Start (UTC) | VCC start | End (UTC) | VCC end | Passes | Misses | Verdict | Photos | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
