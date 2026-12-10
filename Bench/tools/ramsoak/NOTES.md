# RAMSOAK: what the build decided, for the owner to rule on

RAMSOAK.md is the specification. This file lists every place where the ROM had to decide something RAMSOAK.md left
open, and every place it departs from RAMSOAK.md, with the reason. Each item is numbered so a ruling can name it. Items
marked **Departure** do something other than RAMSOAK.md says; the rest fill a gap. Nothing here has been folded into
RAMSOAK.md.

The images these notes describe (`SHA256SUMS`):

| Image | SHA-256 | Row 0 on a good boot |
|---|---|---|
| `ramsoak.bin` | `e1af0714656b564963ee70dced787acd8add6f1485393441d955216a70029161` | `RAMSOAK 1  SUM 17E5 17E5  RAM OK` |
| `ramsoak-pages.bin` | `3cfc97d264dd2940e281777d8ac742f2b47fa9de7b59564262dbc9f758c20832` | `RAMSOAK 1P SUM AC8C AC8C  RAM OK` |

A sum other than `17E5` on the bench means U8 doesn't hold `ramsoak.bin`, or was misread on the way in.

## The image and RAM

1. **The kernel's layout.** The tests that run from RAM are one 512-byte block, `$0800`–`$09FF`, with its master copy
   at the start of the soak's ROM, `$A100`. ZPREAD is at `$0800`, STACK at `$0832`, ROMREADS at `$09A5`. Every byte
   the tests don't use is `$00` (BRK), including `$09C2`–`$09E2`, where the checker kept its chance count. One block
   makes the code check one compare and one copy.

2. **ROMREADS's two changed bytes.** `$09C1` is `RTS`. `$09E3` is `JSR RrMiss`, then `BRA $09B9`, back to the
   checker's own `@Next`, so ROMREADS carries on from the byte after a miss as the checker did. RAMSOAK.md says only
   "a call to the ROM's handler"; the way back is this build's. `imagecheck.mjs` checks `$09A5`–`$09C0` against
   `checker-A.prg` and `checker-B.prg` on every build.

3. **RAM addresses RAMSOAK.md didn't give.** The sums are at `$3980`–`$3983` (ZPREAD's A and B, then STACK's),
   reached by absolute `adc` and `sta` as in the checker's `AddSum`. STACK's buffers are at the checker's own
   `$39D0` and `$39E0`. Zero page `$F0`–`$FF` is all used: the block number, the value under test, ZPREAD's cell count,
   two scratch bytes, and the miss handlers' inputs (`ramsoak.asm` lists each). `$F8`/`$F9`, ZPREAD's pointer, is also
   the ROM code's pointer outside ZPREAD (the ROM sums, the RAM check, the RR handler). `$00` and `$01` are unused.
   Nothing else in RAM is used after the boot check.

## Start-up

4. **The wait.** Three nested register loops: 987,665 cycles, 0.494 s at 2 MHz and 0.988 s at 1 MHz. No RAM is
   touched.

5. **A status read before the VDP set-up.** One read of `$9C01` before the register writes. It resets port A's
   command flip-flop (PICOVDP SPEC.md section 4), which matters only if the card somehow missed the reset RESB gives
   it. It costs one access.

6. **Register 7 is `$F1`.** White text (palette entry 15, `$FFF`) on a black backdrop (entry 1, `$000`). Entry 0 is
   also `$000`, but it is the transparency slot; entry 1 says black outright.

7. **The whole 1 KB at `$0000` is cleared to spaces,** not only the 960 bytes of the name table. It is a simpler loop
   and touches nothing else: the font is at `$0800`.

8. **The fixed rows go up before the boot checks,** with dashes where the sums and the RAM result will go:
   `RAMSOAK 1  SUM ---- ----  RAM --`. Each is filled in when its check ends, so a machine that hangs during a boot
   check shows which one.

9. **The ROM sum** is the 16-bit sum of the bytes of `$A000`–`$FFFF`, as the checker's `RomSum` works it, shown as
   four hex digits. The two sums take the same path; RAMSOAK.md asks for nothing more.

10. **The boot RAM check's pattern** is the address's low byte XOR its high byte, then the complement of that. Each
    pass fills all of `$0200`–`$7FFF` before reading any of it back, so a write that lands at the wrong address
    shows, as well as a cell that doesn't hold. Every difference is a BT miss with its own line.

11. **`RAM OK` or `RAM BAD`.** The first BT miss writes `BAD`; `OK` goes up only if none did.

12. **Departure: the tests start 2.56 s after a reset, not about a second** (RAMSOAK.md, *Risks*, on A22). Measured
    in the emulator at 2 MHz: the wait 0.494 s, the VDP set-up 0.007 s, the two ROM sums 0.600 s, the RAM check
    1.453 s. Shortening it would mean a lighter RAM check. If A22's A/B/A shows the start matters, the owner rules on
    this before S1, as RAMSOAK.md already says.

## The tests

13. **The order in a pass:** code check and copy, ROMREADS, ZPREAD, STACK, the sum check, then the screen. That is
    RAMSOAK.md's order, with the sum check placed between STACK and the screen.

14. **ZPREAD's store is `sta ($F8)`,** through the same pointer as the read-back, and the compare is `cmp` with the
    value in zero page (`$F1`). RAMSOAK.md says "store it" without naming the instruction.

15. **ZPREAD's blocks.** Fifteen blocks of 16 cells: `$02`, `$12`, ... `$D2`, then `$E0`. The last overlaps the one
    before by two cells (`$E0` and `$E1`), so that every pass reads 16 cells and the sum stays the same, and every
    free cell comes round in 15 passes. A block number misread as anything over 14 starts again at block 0, so the
    block can never reach `$F0`.

16. **ZPREAD's sum is `$00 $00`, and can't show a skipped ZPREAD.** Every value `$00`–`$FF` added 16 times is 4,096
    adds, a multiple of 256, so the sum comes back to where it started, whatever the start. A wrong carry or a wrong
    value shows (case 5); a pass in which ZPREAD didn't run at all would not. STACK's sum is `$80 $80`, so a skipped
    STACK does show. If the owner wants the first closed, a marker that ZPREAD writes at its end and the pass checks
    would do it; it isn't in this build.

17. **A miss isn't counted twice.** On a ZP or ST miss the handler gives the test back the value it expected, and that
    goes into the sum. So the sums catch the sum code's own misfetches, such as a `CLC` fetched as `SEC`, and a
    compare that let a wrong value through, without a second SM line for every ZP or ST miss.

18. **STACK's values and its sum.** Round *r* pushes `16r` to `16r+15`, through `PHA`, `PHX` and `PHY` in turn as the
    checker's `PushVal` does, and pulls them back. Each value is compared, then summed. RAMSOAK.md says the sum is
    checked at the pass's end only for ZPREAD; this build checks STACK's sum the same way, as SM.

19. **The RR handler, and which page bits it tries.** It reads the byte again, through its own pointer with low byte
    `$00`, and takes that as EX. If EX equals what the `lda` got, the `lda` was right and the `cmp` misread: XR `--`.
    Otherwise it tries the page bits, as RAMSOAK.md says, but **D5 to D0 only (departure: not D7 and D6).** Those two
    take the page out of the table, `$C0`–`$FF`: D7 into RAM, D6 into IO or into the soak's own ROM. The soak's ROM
    is mostly `$00` past its code, as is the BIOS's from `$F2CE`, so with D6 tried a misread that got `$00` was
    always "explained" by D6 too. For page `$EB` read as `$FB`, D4 alone explained 0 of 256 offsets with D6 tried,
    and 226 of 256 without it.

20. **When more than one page bit explains the byte** (this happens with BIOS content), XR shows all of them OR'd
    together, for example `30`, and the bit counts take none of them. When none explains it, XR is `??` and again no
    bit is counted. On the recorded pages, 6 to 28 offsets of 256 are ambiguous this way, and 0 to 5 can't show at
    all, because the right page and the misread page hold the same byte there:

    | Page, read as | One bit | Ambiguous | Can't show |
    |---|---|---|---|
    | `$DB` as `$FB` | 237 | 18 | 1 |
    | `$D7` as `$F7` | 229 | 23 | 4 |
    | `$CF` as `$EF` | 249 | 6 | 1 |
    | `$CF` as `$DF` | 242 | 14 | 0 |
    | `$EB` as `$FB` | 226 | 25 | 5 |
    | `$E3` as `$F3` | 224 | 28 | 4 |

    On the pages ROM every D5–D0 misread has exactly one explanation, as decision 7 intended.

## The screen

21. **SM and RS lines carry 16-bit values.** A byte each doesn't fit a sum, so their EX-to-BF columns hold the
    expected and the got value, four digits each: `0001 SM 3980 0000 F901   000000`. ADDR is where the sum is kept
    (`3980` ZPREAD's, `3982` STACK's); RS uses `A000`, and its two values are the two ROM sums, also on row 0. The PASS
    column stays where it is. One SM line per sum that's wrong.

22. **BF.** `00` for RR and ZP, where the byte before is always `$00` (ROMREADS's pointer low byte; ZPREAD's pointer
    high byte). `--` for ST, CD and BT, where it isn't kept. For ST it would be the stack cell below the one pulled.

23. **ADDR for ST and CD.** ST shows the stack address the value was pushed to, for example `01EE`. CD shows the RAM
    address of the kernel byte; EX is the master copy's byte, GT the RAM's.

24. **What the bit counts count.** For ZP, ST, CD and BT, every bit of EX XOR GT, in row 3 if it read as 1 and row 4
    if as 0. For RR, the page bit, only when exactly one explains the miss, in row 3 if the page was read with the bit
    set. SM and RS count no bits. So rows 3 and 4 add up to MISS only when every miss is a one-bit one of those kinds.

25. **RS and BT have no count on row 2,** since RAMSOAK.md's layout has none. They count in MISS and get lines. Row 2
    adds up to MISS only when the boot checks found nothing.

26. **Departure: every count stops at all F,** not only the bit counts: PASS at `FFFFFF` (about 51 days at 2 MHz),
    MISS at `FFFF`, the test counts and NMI at their widths. A count that wrapped would look small, and a wrapped MISS
    would write over row 6. Past `FFFF` misses, row 22 is still rewritten, numbered `FFFF`.

27. **The PASS column of a miss line** is the pass count on the screen when the miss was found: the passes finished
    before the one it was in. Boot misses show `000000`.

28. **The heartbeat** is `|`, `/`, `-`, `\` in turn, chosen by the value of the pass count's last digit, so it turns
    once a pass and the count alone sets it.

29. **The title tells the two ROMs apart:** `RAMSOAK 1` on `ramsoak.bin`, `RAMSOAK 1P` on `ramsoak-pages.bin`, so a
    photo of the screen says which EEPROM is in U8.

30. **VDP traffic.** 15 port accesses a pass when PASS doesn't carry (9 for PASS, 6 for the heartbeat), and 6 more
    for each digit it carries into, against RAMSOAK.md's "about 30". A one-bit miss on rows 6–21 takes 74, 58 of them
    writes, against RAMSOAK.md's "about 45 writes"; one on row 22 takes 5 more writes. These are counted from the
    code. None is inside a test loop.

## NMI, BRK and IRQ

31. **Departure: the NMI count goes up through port B,** not port A. An NMI can arrive between the two writes of a
    port A command; using port A then would spoil the foreground's command. Port B has its own pointer and flip-flop
    (PICOVDP SPEC.md section 4, which gives this reason for it). The handler reads port B's status first, uses only
    the registers and the stack, and returns. Case 9 takes an NMI between the two halves of a port A command and the
    screen stays right.

32. **The crash handler uses port B too,** after a status read to reset its flip-flop, so a crash in the middle of a
    foreground command still gets its line out.

33. **The address on row 23.** For a BRK, the BRK's own address (the pushed PC less 2): PC sent to `$A000` shows
    `BRK AT A000`. For an IRQ, the pushed PC, where it came in. P is shown as pushed.

## The proof

34. **Extra cases.** Besides RAMSOAK.md's cases 1 to 8, the proof runs: 1r, a clean boot and 100 passes from random
    RAM and VRAM (the emulator clears both at a cold reset, the board doesn't); 9, the NMI cases; 10, PASS and NMI
    at their limit; p1 and p2, the clean case and an RR miss on the pages ROM.

35. **Case 10 sets the counts near their limit through the debugger,** writing `FFFFFE` and `FE` into VRAM. That is
    the only case that writes VRAM; it tests the counting, not detection.

36. **Two things about AC6502-EMULATOR 3.7.1 the proof works around**, neither a fault in the soak:
    - `screen.png` is the last complete frame, which can be a frame behind VRAM. The first PNG of the BRK case showed
      `RAM --` and no BRK line. Each PNG is now taken after two frames' worth of cycles.
    - A STP ends a headless run (`HeadlessHost.ts`), so case 7 takes its screen before the STP, with the STP byte
      reading as a NOP while the frames catch up (a ROM-space write, put back before the STP runs).

    Neither is a difference between the emulator and the board, so neither is filed as an emulator issue.

37. **The time per pass** is 529,655 cycles in the emulator, 0.265 s at 2 MHz, against RAMSOAK.md's estimate of
    450,000. That is about 13,594 passes an hour (`00351A`) and 108,750 in 8 hours (`01A8CE`). *Inference:* the board
    takes the same, if the emulator counts each instruction's cycles as the W65C02S does. The clean-soak rule (the
    pass count within 2% of the elapsed time) can use 0.265 s a pass; the 1 MHz figure would be 0.530 s.
