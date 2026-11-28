# RAMRIG: the proof before any chip

Written by `rigcheck.py` on 2026-11-28 (RAMRIG.md, *The proof before any chip*). **Every check passes.**

## What was run

- **The firmware:** each build's `ramrig.hex`, the bytes avrdude would flash, read back from the hex file and run by a cycle-accurate interpreter for the instructions it contains. Any other instruction stops the run.
  - `build/normal/ramrig.hex`: SHA-256 `546ff8ad28cc07f9441bde4c9eb0a7c982801fa8fcb30c3e7026880243524a0d`.
  - `build/inject/ramrig.hex`: SHA-256 `ab6c0c68fd45f5447664c52b27069555bf6f5b8c4455fd0da796667a01ead45c`.
  - `build/fixed/ramrig.hex`: SHA-256 `18909aab421f88c396306349c0c784e1caf84d9e7002a51d598188b19c67842d`.
  - `build/alternate/ramrig.hex`: SHA-256 `33116c7c9c7202450c0ddf836a4a07843ee0ba9c9aa029aec9403ace87a4a255`.
- **The circuit around it:** the Mega's ports as the pins see them (an OUT changes its pin at the end of its clock; IN PINF reads the pins latched half a clock earlier, datasheet pp. 69-70), the 74HC00's three gates, and an ideal AS6C62256: it drives its byte while /CE and /OE are low and stores on /WE rising with /CE low. Its power-on contents are a fixed pseudo-random byte per address (`busmodel.garbage`), the same in the model.
- **The bus it must make:** `busmodel.py`'s W65C02S running `scoperom.bin`'s loop from `Pass` on the rig's bus, with the same RAM and the same faults. A floating data bus reads as an arbitrary, varying byte, so a firmware that used one would leave the model's path.
- **Pokes:** state set from outside to reach in a few passes what takes minutes. Each is listed with its scenario, and the expected results account for it.

## The checks

- pass: the 50 register addresses and bit numbers the interpreter uses match avr-libc's iomxx0_1.h and common.h
- pass: busmodel.py reproduces every one of 180,000 Harte W65C02S cases for the loop's 18 opcodes ($2D, $3A, $49, $5D, $80, $86, $89, $8D, $9C, $A0, $A2, $A9, $B1, $C8, $D0, $DD, $E0, $E8) cycle for cycle (address, value, read/write) and in the final registers, flags and memory
- pass: scoperom.bin from reset's jump to Pass: 3,000 instructions single-stepped (the pass start, the reference read and its pulse, page $C0 and the change to $C1): PC, A, X, Y and cycles agree
- pass: scoperom.bin, two whole passes: 132 stops at Pass, Page, Strobe, Miss, ProbeMiss, Rise, RiseStore agree in label, cycle count since the first Pass, A, X and Y (517,536 cycles)
- pass: scoperom.bin, the pass wrap: 1,400 instructions from page $FE's start through bra Pass, the next pass's reference read and its pulse agree
- pass: scoperom-fake.bin, the D5 miss at $D7/Y $80 (the probed-bit path): 140 instructions single-stepped from the read before it agree
- pass: scoperom-fake.bin, the D4 miss at $E3/Y $40 (the other-bit path): 60 instructions single-stepped from the read before it agree
- pass: clean: 776,304 bus cycles, each the model's: address, R/W, who drives the data (the RAM or the Mega) and the byte
- pass: clean: every cycle is 8 clocks (500 ns), PHI2 high for 4 and low for 4; only the 3 cycle(s) a status line paused are longer, in PHI2-low
- pass: clean: in every cycle A0-A7 change 1 clock after PHI2 falls, A8-A15 2 clocks after, PHI2 rises 4 clocks after; PORTB is written only then (and at +5 for PA0's edges)
- pass: clean: the address and RWB never change while PHI2 is high
- pass: clean: the Mega never drives the data port while /CE and RB are both low (the pins checked at every one of the run's pin changes)
- pass: clean: the Mega drives its cycles from 5 clocks after PHI2 falls (1 after it rises; 6 on the page byte's ROM read, whose drive is guarded) until 3 clocks after the next fall, PORTF steady, and never drives a RAM cycle
- pass: clean: every read of $3B and $3C (96,768) is sampled by IN PINF at its cycle's slot 7, 94 ns after PHI2 rose, into the register the check uses (r15 $3B, r20 $3C), and sees the RAM's byte
- pass: clean: each of the 587 annotated instructions it ran executed at the slot its listing comment gives
- pass: clean: PA0's stand-in (PB2) falls and rises 6 times, each 5 clocks into the cycle after a VIA write of $00 or $FF to $9401 (312 ns after PHI2 falls), as the model's writes
- pass: clean: for each pulse, the last PHI2 fall before PA0 falls ends the write cycle, and the cycle 12 falls before that reads $003C, as watch.py assumes
- pass: clean: 3 pulse(s) of 15 cycles (3): watch.py classes each as the 6502's path says (reference 15, other bits 51, D5 99)
- pass: clean: the start banner: RR normal start v1.0
- pass: clean: 3 status line(s), each field as the model's run gives it (passes, reads checked, wrong reads of each byte and per bit, the sticky bits, J9's record, new since the last line, the first of those, lost) and the previous pause's length
  - `RR normal n=1 r=32256 sb=00 sc=00 j9=FF l=0 t=0 q=Q b=0 c=0 B=0 C=0 d=0 f=-`
  - `RR normal n=465 r=14999040 sb=00 sc=00 j9=FF l=0 t=861 q=T b=0 c=0 B=0 C=0 d=0 f=-`
  - `RR normal n=466 r=15031296 sb=00 sc=00 j9=FF l=0 t=977 q=D b=0 c=0 B=0 C=0 d=0 f=-`
- pass: clean: 3 pause(s), each at Pass's first cycle after PHI2 fell: PHI2 low, RB and WB high, the Mega not driving, no port written, and the replay resumed where it stopped (lengths 863 us, 979 us, 1802 us)
- pass: clean: the LED (PB7) toggles once a pass (3 toggles in 3 passes; the first pass's toggle comes with its first cycle)
- pass: clean: the dump on request lists the log, oldest first: 0 entries, each a miss the model's run made, in order
- pass: clean: before the replay, 82 write cycles set the RAM as the reset code leaves it: $3B = $00, $3C = $C0 and the 80 loop bytes at $0200 from scoperom.bin; nothing else
- pass: clean: MCUCR gets JTD and PUD written twice, 1 clock(s) apart (the datasheet's timed sequence: within four cycles), so JTAG lets go of PF4-PF7 and no pull-up loads the data port
- pass: clean: the watchdog is switched off (WDCE|WDE, then 0, within four cycles)
- pass: clean: no write with the data bus undriven, no address change while the RAM drives, no contention, from reset on
- pass: clean: the image is 5,726 bytes, clear of the bootloader at $3E000
- pass: clean: at each of 48,381 entries to the Read loop (HOT_TOP, HEAD_S_TOP, HOT_INJ) every constant register holds its value
- pass: faults: 1,035,785 bus cycles, each the model's: address, R/W, who drives the data (the RAM or the Mega) and the byte
- pass: faults: every cycle is 8 clocks (500 ns), PHI2 high for 4 and low for 4; only the 3 cycle(s) a status line paused are longer, in PHI2-low
- pass: faults: in every cycle A0-A7 change 1 clock after PHI2 falls, A8-A15 2 clocks after, PHI2 rises 4 clocks after; PORTB is written only then (and at +5 for PA0's edges)
- pass: faults: the address and RWB never change while PHI2 is high
- pass: faults: the Mega never drives the data port while /CE and RB are both low (the pins checked at every one of the run's pin changes)
- pass: faults: the Mega drives its cycles from 5 clocks after PHI2 falls (1 after it rises; 6 on the page byte's ROM read, whose drive is guarded) until 3 clocks after the next fall, PORTF steady, and never drives a RAM cycle
- pass: faults: every read of $3B and $3C (129,024) is sampled by IN PINF at its cycle's slot 7, 94 ns after PHI2 rose, into the register the check uses (r15 $3B, r20 $3C), and sees the RAM's byte
- pass: faults: each of the 1,613 annotated instructions it ran executed at the slot its listing comment gives
- pass: faults: PA0's stand-in (PB2) falls and rises 26 times, each 5 clocks into the cycle after a VIA write of $00 or $FF to $9401 (312 ns after PHI2 falls), as the model's writes
- pass: faults: for each pulse, the last PHI2 fall before PA0 falls ends the write cycle, and the cycle 12 falls before that reads $003C, as watch.py assumes (13 for the 1 pulse(s) whose read crossed a page: the 6502's dummy cycle, the same on the ACE)
- pass: faults: 13 pulse(s) of 15 cycles (3), 51 cycles (7), 99 cycles (3): watch.py classes each as the 6502's path says (reference 15, other bits 51, D5 99)
- pass: faults: the start banner: RR normal start v1.0
- pass: faults: 3 status line(s), each field as the model's run gives it (passes, reads checked, wrong reads of each byte and per bit, the sticky bits, J9's record, new since the last line, the first of those, lost) and the previous pause's length
  - `RR normal n=1 r=32256 sb=31 sc=FF j9=0C l=0 t=0 q=Q b=65542 c=10 B=65540,0,0,0,1,1,0,0 C=4,2,1,1,1,3,1,2 d=65552 f=?`
  - `RR normal n=2 r=64512 sb=31 sc=FF j9=0C l=0 t=3358 q=Q b=65542 c=11 B=65540,0,0,0,1,1,0,0 C=4,2,1,1,2,3,1,2 d=1 f=C0,00,00,D0`
  - `RR normal n=4 r=129024 sb=71 sc=FF j9=0C l=0 t=3464 q=D b=65543 c=12 B=65540,0,0,0,1,1,1,0 C=4,2,1,1,2,3,1,3 d=2 f=C0,00,40,C0`
- pass: faults: 3 pause(s), each at Pass's first cycle after PHI2 fell: PHI2 low, RB and WB high, the Mega not driving, no port written, and the replay resumed where it stopped (lengths 3360 us, 3466 us, 26179 us)
- pass: faults: the LED (PB7) toggles once a pass (4 toggles in 4 passes; the first pass's toggle comes with its first cycle)
- pass: faults: the dump on request lists the log, oldest first: 19 entries, each a miss the model's run made, in order
- pass: faults: before the replay, 82 write cycles set the RAM as the reset code leaves it: $3B = $00, $3C = $C0 and the 80 loop bytes at $0200 from scoperom.bin; nothing else
- pass: faults: MCUCR gets JTD and PUD written twice, 1 clock(s) apart (the datasheet's timed sequence: within four cycles), so JTAG lets go of PF4-PF7 and no pull-up loads the data port
- pass: faults: the watchdog is switched off (WDCE|WDE, then 0, within four cycles)
- pass: faults: no write with the data bus undriven, no address change while the RAM drives, no contention, from reset on
- pass: faults: the image is 5,726 bytes, clear of the bootloader at $3E000
- pass: faults: at each of 64,508 entries to the Read loop (HOT_TOP, HEAD_S_TOP, HOT_INJ) every constant register holds its value
  - Where the rig's "ROM" differs from the ACE's: the D6 miss at $E0/Y $70 reads page $A0, the reset code's page; the rig drives $A0 (the page read), the ACE's ROM holds $8D at $A070
- pass: inject: 517,702 bus cycles, each the model's: address, R/W, who drives the data (the RAM or the Mega) and the byte
- pass: inject: every cycle is 8 clocks (500 ns), PHI2 high for 4 and low for 4; only the 1 cycle(s) a status line paused are longer, in PHI2-low
- pass: inject: in every cycle A0-A7 change 1 clock after PHI2 falls, A8-A15 2 clocks after, PHI2 rises 4 clocks after; PORTB is written only then (and at +5 for PA0's edges)
- pass: inject: the address and RWB never change while PHI2 is high
- pass: inject: the Mega never drives the data port while /CE and RB are both low (the pins checked at every one of the run's pin changes)
- pass: inject: the Mega drives its cycles from 5 clocks after PHI2 falls (1 after it rises; 6 on the page byte's ROM read, whose drive is guarded) until 3 clocks after the next fall, PORTF steady, and never drives a RAM cycle
- pass: inject: every read of $3B and $3C (64,512) is sampled by IN PINF at its cycle's slot 7, 94 ns after PHI2 rose, into the register the check uses (r15 $3B, r20 $3C), and sees the RAM's byte
- pass: inject: each of the 1,174 annotated instructions it ran executed at the slot its listing comment gives
- pass: inject: PA0's stand-in (PB2) falls and rises 8 times, each 5 clocks into the cycle after a VIA write of $00 or $FF to $9401 (312 ns after PHI2 falls), as the model's writes
- pass: inject: for each pulse, the last PHI2 fall before PA0 falls ends the write cycle, and the cycle 12 falls before that reads $003C, as watch.py assumes
- pass: inject: 4 pulse(s) of 15 cycles (2), 51 cycles (1), 99 cycles (1): watch.py classes each as the 6502's path says (reference 15, other bits 51, D5 99)
- pass: inject: the start banner: RR inject start v1.0 inject=80
- pass: inject: 1 status line(s), each field as the model's run gives it (passes, reads checked, wrong reads of each byte and per bit, the sticky bits, J9's record, new since the last line, the first of those, lost) and the previous pause's length
  - `RR inject n=2 r=64512 sb=00 sc=21 j9=DE l=0 t=0 q=Q b=0 c=2 B=0 C=1,0,0,0,0,1,0,0 d=2 f=D7,00,00,F7`
- pass: inject: 1 pause(s), each at Pass's first cycle after PHI2 fell: PHI2 low, RB and WB high, the Mega not driving, no port written, and the replay resumed where it stopped (lengths 1185 us)
- pass: inject: the LED (PB7) toggles once a pass (2 toggles in 2 passes; the first pass's toggle comes with its first cycle)
- pass: inject: before the replay, 82 write cycles set the RAM as the reset code leaves it: $3B = $00, $3C = $C0 and the 80 loop bytes at $0200 from scoperom.bin; nothing else
- pass: inject: MCUCR gets JTD and PUD written twice, 1 clock(s) apart (the datasheet's timed sequence: within four cycles), so JTAG lets go of PF4-PF7 and no pull-up loads the data port
- pass: inject: the watchdog is switched off (WDCE|WDE, then 0, within four cycles)
- pass: inject: no write with the data bus undriven, no address change while the RAM drives, no contention, from reset on
- pass: inject: the image is 5,870 bytes, clear of the bootloader at $3E000
- pass: inject: at each of 32,254 entries to the Read loop (HOT_TOP, HEAD_S_TOP, HOT_INJ) every constant register holds its value
- pass: fixed: 6,037 bus cycles, each a read of $003C, the RAM driving its byte, with the faulty SRAM's wrong bits on 41 of them
- pass: fixed: every cycle is 8 clocks, PHI2 high 4 and low 4 (but the low phase of each of the 2 paused cycles)
- pass: fixed: A0-A15 never written in the loop: the address never changes; RWB high throughout; nothing moves while PHI2 is high
- pass: fixed: the Mega never drives the data port; no contention
- pass: fixed: every read (6,037) is sampled once, by IN PINF at its slot 7 (2 clocks after PHI2 rises), and sees the RAM's byte
- pass: fixed: each annotated instruction ran at its listing's slot
- pass: fixed: faults land on the block ends that the line must catch: cycles [4029, 4030, 4031, 4032] (the reads just before the first pause, at cycle 4032, and the first one after it)
- pass: fixed: 2 status lines, at block starts (cycles [4032, 6032]); the countdown set to 0 after 4,015, 6,015 cycles, so each line counts a minute's 7,500,000 blocks. Each has the misses and sticky bits of every read before its pause, the misses since the line before (d), and the previous pause's length (t, measured by the simulation, within 2 us): `RR fixed n=7500000 r=120000000 sb=00 sc=BF t=0 q=T c=39 d=39`; `RR fixed n=15000000 r=240000000 sb=00 sc=BF t=711 q=T c=41 d=2`
- pass: fixed: each pause (713 us, 727 us) begins at a block's start with PHI2 low, RB high and the Mega not driving; no port is written during it, and the replay resumes at cycle 1's slot 1
- pass: fixed: before the replay, 82 write cycles set the RAM as the reset code leaves it: $3B = $00, $3C = $C0 and the 80 loop bytes at $0200 from scoperom.bin; nothing else
- pass: fixed: MCUCR gets JTD and PUD written twice, 1 clock(s) apart (the datasheet's timed sequence: within four cycles), so JTAG lets go of PF4-PF7 and no pull-up loads the data port
- pass: fixed: the watchdog is switched off (WDCE|WDE, then 0, within four cycles)
- pass: fixed: no write with the data bus undriven, no address change while the RAM drives, no contention, from reset on
- pass: fixed: the image is 1,928 bytes, clear of the bootloader at $3E000
- pass: fixed: at each of 375 entries to the block loop (L2_TOP): r0 = $00, r6 = $3B, r7 = $3C, r16 = PHI2 low, r17 = PHI2 high (RWB and the PA0 stand-in high in both), r19 = $C0; every constant register holds its value
- pass: alternate: 6,053 bus cycles, each a read of $003B and $003C by turns, the RAM driving its byte, with the faulty SRAM's wrong bits on 31 of them
- pass: alternate: every cycle is 8 clocks, PHI2 high 4 and low 4 (but the low phase of each of the 2 paused cycles)
- pass: alternate: A0-A7 written once a cycle, 1 clock after PHI2 falls (3 before it rises); A8-A15 never; RWB high throughout; nothing moves while PHI2 is high
- pass: alternate: the Mega never drives the data port; no contention
- pass: alternate: every read (6,053) is sampled once, by IN PINF at its slot 7 (2 clocks after PHI2 rises), and sees the RAM's byte
- pass: alternate: each annotated instruction ran at its listing's slot
- pass: alternate: faults land on the block ends that the line must catch: cycles [4060, 4061, 4062, 4063, 4064] (the reads just before the first pause, at cycle 4064, and the first one after it)
- pass: alternate: 2 status lines, at block starts (cycles [4064, 6048]); the countdown set to 0 after 4,031, 6,015 cycles, so each line counts a minute's 3,750,000 blocks. Each has the misses and sticky bits of every read before its pause, the misses since the line before (d), and the previous pause's length (t, measured by the simulation, within 2 us): `RR alternate n=3750000 r=120000000 sb=DA sc=AD t=0 q=T c=29 d=29`; `RR alternate n=7500000 r=240000000 sb=DB sc=AD t=752 q=T c=31 d=2`
- pass: alternate: each pause (754 us, 772 us) begins at a block's start with PHI2 low, RB high and the Mega not driving; no port is written during it, and the replay resumes at cycle 1's slot 1
- pass: alternate: before the replay, 82 write cycles set the RAM as the reset code leaves it: $3B = $00, $3C = $C0 and the 80 loop bytes at $0200 from scoperom.bin; nothing else
- pass: alternate: MCUCR gets JTD and PUD written twice, 1 clock(s) apart (the datasheet's timed sequence: within four cycles), so JTAG lets go of PF4-PF7 and no pull-up loads the data port
- pass: alternate: the watchdog is switched off (WDCE|WDE, then 0, within four cycles)
- pass: alternate: no write with the data bus undriven, no address change while the RAM drives, no contention, from reset on
- pass: alternate: the image is 2,208 bytes, clear of the bootloader at $3E000
- pass: alternate: at each of 187 entries to the block loop (L2_TOP): r0 = $00, r6 = $3B, r7 = $3C, r16 = PHI2 low, r17 = PHI2 high (RWB and the PA0 stand-in high in both), r19 = $C0; every constant register holds its value
- pass: the 50 instructions the firmware ran (adc, add, adiw, and, andi, bclr, bld, brbc, brbs, bst, com, cp, cpc, cpi, cpse, dec, eor, in, inc, jmp, ld, ldd, ldi, lds, lpm, lsr, mov, movw, nop, or, ori, out, pop, push, rcall, ret, rjmp, ror, sbc, sbci, sbis, sbiw, sbrc, sbrs, st, std, sts, sub, subi, swap) each took the clocks the datasheet's Instruction Set Summary gives (pp. 404-406; RCALL 4, RET 5 and JMP 3 with the ATmega2560's 3-byte PC; branches 1 or 2; skips 1, 2 or 3; LD, ST, LDS, STS, PUSH and POP 2; LPM 3)

## The scenarios

### clean

The normal build, an ideal SRAM, three passes: a status line asked for after pass 1, the minute's line after pass 2 (the countdown set to 1 at its start), a line and the log's dump asked for after pass 3.

- 5,883,978 instructions, 6,315,603 clocks (394.7 ms of the rig's time), 776,304 bus cycles, 48,384 `lda ($3B),y`; interpreted in 22 s.
- Pokes: the minute's countdown (TCNT0:OCR0A) set to 1 at pass 2's start.
- Request bytes: `S` during pass 1, `D` during pass 3.
- Pauses: 863 us, 979 us, 1802 us.
- Floating-bus samples (the page byte's ROM cycle, sampled before the guarded drive and then replaced by the page read): 48,384.

### faults

The normal build, a faulty SRAM returning wrong bits on chosen reads, four passes: every path a wrong pointer byte can take (listed below), lines after passes 1 and 2 and a line with the dump after pass 4; H3B's count for pattern $01 set to 65,535 at the start, so the first $3B miss carries out of its low 16 bits through the queue.

- 8,078,184 instructions, 8,861,214 clocks (553.8 ms of the rig's time), 1,035,785 bus cycles, 64,512 `lda ($3B),y`; interpreted in 32 s.
- Pokes: H3B's count for pattern $01 set to 65,535 in its low 16 bits at pass 1's start.
- Request bytes: `S` during pass 1, `S` during pass 2, `D` during pass 4.
- Pauses: 3360 us, 3466 us, 26179 us.
- Floating-bus samples (the page byte's ROM cycle, sampled before the guarded drive and then replaced by the page read): 64,509.
- Misses, in order (page, Y, the $3B read, the $3C read):
  - $C3/Y $10 in pass 1: $3B read $00, $3C read $E3 — D5 0 to 1: the probed bit's path (STROBE_J, PROBE)
  - $C5/Y $20 in pass 1: $3B read $00, $3C read $C4 — D0 1 to 0: the other bits' path (OTHER)
  - $C7/Y $05 in pass 1: $3B read $01, $3C read $C7 — $3B wrong, no page crossed: cmp sees nothing (TAIL_S, then HEAD_S)
  - $C7/Y $06 in pass 1: $3B read $01, $3C read $C7 — the second of four in a row
  - $C7/Y $07 in pass 1: $3B read $01, $3C read $C7 — the third
  - $C7/Y $08 in pass 1: $3B read $01, $3C read $C7 — the fourth
  - $C9/Y $F0 in pass 1: $3B read $20, $3C read $C9 — $3B wrong, b + Y crosses a page: cmp sees page $CA (CROSS)
  - $D2/Y $30 in pass 1: $3B read $00, $3C read $F3 — D5 and D0 at once: the probed bit's path
  - $D3/Y $40 in pass 1: $3B read $00, $3C read $D0 — D0 and D1 at once: the other bits' path
  - $D4/Y $50 in pass 1: $3B read $00, $3C read $54 — D7 1 to 0: page $54, the RAM's; its byte there isn't $D4 (TAIL_R)
  - $D6/Y $60 in pass 1: $3B read $00, $3C read $56 — D7 1 to 0 to page $56, where the RAM holds $D6: cmp sees nothing; logged marked (RSIL), counted at the next line
  - $D8/Y $F8 in pass 1: $3B read $10, $3C read $D7 — both bytes wrong, a page crossed back to $D8: cmp sees nothing; marked (XSIL)
  - $DA/Y $FF in pass 1: $3B read $00, $3C read $FA — a miss at Y $FF, then the page end
  - $DB/Y $FE in pass 1: $3B read $01, $3C read $DB — $3B wrong at Y $FE: TAIL_S at its highest Y
  - $E0/Y $70 in pass 1: $3B read $00, $3C read $A0 — D6 1 to 0: page $A0, where the rig drives $A0 and the ACE's ROM another byte
  - $FE/Y $FF in pass 1: $3B read $00, $3C read $EE — the last page's last read, then the pass wrap
  - $C0/Y $00 in pass 2: $3B read $00, $3C read $D0 — the reference read's page byte (REF_M, REF_VIS, STROBE_J)
  - $C0/Y $00 in pass 3: $3B read $40, $3C read $C0 — the reference read's $3B: cmp sees nothing (REF_EV, STROBE_D)
  - $C0/Y $00 in pass 4: $3B read $00, $3C read $40 — the reference read to page $40, where the RAM holds $C0 (REF_M, REF_D, STROBE_D)

### inject

The inject build, an ideal SRAM, two passes: the injection on pass 1 (D5) and, with its countdown set to 1 at pass 2's start, on pass 2 (D0), and a line after pass 2.

- 3,921,528 instructions, 4,209,033 clocks (263.1 ms of the rig's time), 517,702 bus cycles, 32,256 `lda ($3B),y`; interpreted in 16 s.
- Pokes: the injection countdown (OCR0B) set to 1 at pass 2's start.
- Request bytes: `S` during pass 2.
- Pauses: 1185 us.
- Floating-bus samples (the page byte's ROM cycle, sampled before the guarded drive and then replaced by the page read): 32,256.
- Misses, in order (page, Y, the $3B read, the $3C read):
  - $D7/Y $00 in pass 1: $3B read $00, $3C read $F7
  - $D7/Y $00 in pass 2: $3B read $00, $3C read $D6

## Phase 2: the address question

Each phase-2 build was run from reset to its second status line. The countdown to the minute's line (24 bits, r26-r28) was set to 0 at the loop's top once 4,000 and then 6,000 bus cycles were done, so the block then in progress ended the minute. The faulty SRAM flipped bits on chosen reads, among them the last reads of the first line's block (each handled by a different piece of the block's end: the OR the minute's branch moves, the due path's own sample, the last sticky bits, the sample the pause checks) and the first read after the pause (counted once, in the second line).

### fixed

- 82,283 instructions, 119,460 clocks, 6,037 bus cycles, 41 with wrong bits; interpreted in 0 s.
- Pauses at cycles 4,032, 6,032: 713 us, 727 us.
- Lines: `RR fixed n=7500000 r=120000000 sb=00 sc=BF t=0 q=T c=39 d=39`; `RR fixed n=15000000 r=240000000 sb=00 sc=BF t=711 q=T c=41 d=2`.
- Faults (the k-th read of the address, from 1, and the bits it flips): $003C read 5 ^$20, $003C read 6 ^$01, $003C read 7 ^$01, $003C read 100 ^$04, $003C read 101 ^$04, $003C read 102 ^$04, $003C read 103 ^$04, $003C read 104 ^$04, $003C read 105 ^$04, $003C read 106 ^$04, $003C read 107 ^$04, $003C read 108 ^$04, $003C read 109 ^$04, $003C read 110 ^$04, $003C read 111 ^$04, $003C read 112 ^$04, $003C read 113 ^$04, $003C read 114 ^$04, $003C read 115 ^$04, $003C read 116 ^$04, $003C read 117 ^$04, $003C read 118 ^$04, $003C read 119 ^$04, $003C read 120 ^$04, $003C read 121 ^$04, $003C read 122 ^$04, $003C read 123 ^$04, $003C read 124 ^$04, $003C read 125 ^$04, $003C read 126 ^$04, $003C read 127 ^$04, $003C read 128 ^$04, $003C read 129 ^$04, $003C read 130 ^$04, $003C read 131 ^$04, $003C read 999 ^$81, $003C read 4030 ^$10, $003C read 4031 ^$02, $003C read 4032 ^$08, $003C read 4033 ^$20, $003C read 5000 ^$01.

### alternate

- 83,701 instructions, 121,610 clocks, 6,053 bus cycles, 31 with wrong bits; interpreted in 0 s.
- Pauses at cycles 4,064, 6,048: 754 us, 772 us.
- Lines: `RR alternate n=3750000 r=120000000 sb=DA sc=AD t=0 q=T c=29 d=29`; `RR alternate n=7500000 r=240000000 sb=DB sc=AD t=752 q=T c=31 d=2`.
- Faults (the k-th read of the address, from 1, and the bits it flips): $003B read 3 ^$02, $003B read 60 ^$40, $003B read 61 ^$40, $003B read 62 ^$40, $003B read 63 ^$40, $003B read 64 ^$40, $003B read 65 ^$40, $003B read 66 ^$40, $003B read 67 ^$40, $003B read 68 ^$40, $003B read 69 ^$40, $003B read 70 ^$40, $003B read 71 ^$40, $003B read 72 ^$40, $003B read 73 ^$40, $003B read 74 ^$40, $003B read 75 ^$40, $003B read 76 ^$40, $003B read 77 ^$40, $003B read 78 ^$40, $003B read 79 ^$40, $003B read 801 ^$08, $003B read 2031 ^$10, $003B read 2032 ^$80, $003B read 2033 ^$01, $003C read 3 ^$20, $003C read 4 ^$01, $003C read 500 ^$80, $003C read 2031 ^$04, $003C read 2032 ^$08, $003C read 2600 ^$01.

## What this proof does not cover

- **The minute's 464 passes** were not run end to end; the countdown was set to 1 (`clean`, pass 2). The countdown's decrement, its zero test, the line and the reload to 464 ran; the pass count the line gives follows the countdown (465 after that poke).
- **An H3B count wrapping its low 16 bits** after 65,536 real misses: set by a poke (`faults`).
- **A marked entry overwritten before a pause counted it** (more than 1,024 misses in a minute, `l=` above 0): not exercised.
- **Phase 2's minute** (7,500,000 blocks of the fixed build, 3,750,000 of the alternate) was not run end to end: the countdown was set to 0 twice in each build. Its decrement, its borrow, the line and the reload ran; the line's block count follows the countdown.
- **Analog behaviour:** gate delays, edge rates, ringing and the RAM's access time are not modelled; the timing checks are of the clocks at which the Mega changes its pins.

