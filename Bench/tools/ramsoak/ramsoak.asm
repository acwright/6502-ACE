; Bench/tools/ramsoak/ramsoak.asm: RAMSOAK 1, the unattended RAM soak for the ACE (RAMSOAK.md). Author: A.C. Wright.
;
; A ROM for U8 that needs no BIOS, no serial port and no host. It checks the ROM and the RAM once at reset, then runs
; passes for ever: each pass checks the tests' own code, then runs ROMREADS, ZPREAD and STACK from RAM, so their
; opcode and operand fetches hit U7 as the checker's did. Every miss goes on the screen of the PICO9918 PRO (U3) and
; stays there: VRAM, which U7 can't change, is the record. Interrupts stay off; BRK and IRQ show where they happened
; and stop; NMI is counted and returned from.
;
; Build with build.sh. -D PAGES=1 builds the second ROM, whose $C000-$FFF9 holds each byte's own page number in place
; of BIOS 2.2.0's bytes (RAMSOAK.md decision 7).
;
; Screen (40 x 24 text, names at VRAM $0000):
;   row 0    RAMSOAK 1  SUM ssss ssss  RAM OK      the boot checks (1P on the pages ROM)
;   row 1    PASS pppppp  MISS mmmm  NMI nn  |     the counters and the heartbeat
;   row 2    RR 0000 ZP 0000 ST 0000 SM 00 CD 00   misses by test
;   rows 3-4 bits read as 1 that should be 0, and as 0 that should be 1, D7 to D0
;   row 5    the column heads
;   rows 6-21  the first 16 misses, in order, each written once
;   row 22   LAST and the newest miss after the first 16
;   row 23   a BRK or IRQ, written once
; Every count is hex and stops at all F.

.setcpu "65C02"

.ifndef PAGES
PAGES = 0
.endif

; ---- The machine: AC6502-BIOS BIOS.inc, and the ACE Rev 1.0 netlist (U19 and U20 decode, U3 MODE0/1 on A0/A1) --------
VC_DATA         := $9C00                ; port A: the foreground's
VC_REG          := $9C01
VC_DATA2        := $9C02                ; port B: the NMI and crash handlers' own. Each pair has its own pointer and
VC_REG2         := $9C03                ;   flip-flop (PICOVDP SPEC.md section 4), so an NMI between the two halves of
                                        ;   a port A command can't spoil it

; ---- RAM ---------------------------------------------------------------------------------------------------------
KRAM            = $0800                 ; the kernel runs here (ramsoak.cfg); $0800-$09FF
CurPage         := $39AE                ; ROMREADS's page, at the checker's own address (checker-A.lst line 413)
ZSumA           := $3980                ; ZPREAD's Fletcher sum, A and B, absolute as in the checker's AddSum
ZSumB           := $3981
SSumA           := $3982                ; STACK's
SSumB           := $3983
StackBuf        := $39D0                ; 16: the values pushed (the checker's addresses)
StackGot        := $39E0                ; 16: the values pulled

; Zero page: $02-$EF are ZPREAD's cells (ROMREADS's pointer, $3B/$3C, among them); $F0-$FF are the soak's.
ZBLK            = $F0                   ; ZPREAD's block, 0-14
VAL             = $F1                   ; the value under test (ZPREAD; STACK's round)
CNT             = $F2                   ; ZPREAD's cells left in the block
T0              = $F3                   ; scratch: IncField, RecordMiss
T1              = $F4                   ; ZPREAD's block base; the boot RAM check's pattern
MT              = $F5                   ; a miss: its test (T_RR ...)
MADL            = $F6                   ; ... its address
MADH            = $F7
PTR             = $F8                   ; 2: ZPREAD's pointer, high byte $00; outside ZPREAD, the ROM code's pointer
MV0             = $FA                   ; ... its values: EX, GT, XR (RR); or two 16-bit values, high byte first
MV1             = $FB
MV2             = $FC
MV3             = $FD
MSET            = $FE                   ; ... its bits read as 1 that should be 0
MCLR            = $FF                   ; ... and as 0 that should be 1

; ---- Tests -------------------------------------------------------------------------------------------------------
T_RR            = 0
T_ZP            = 1
T_ST            = 2
T_SM            = 3
T_CD            = 4
T_RS            = 5
T_BT            = 6
K_RR            = 0                     ; how a test's line reads: EX, GT and the page bits that explain GT
K_DATA          = 1                     ;   EX, GT and EX XOR GT
K_SUM           = 2                     ;   two 16-bit sums, expected and got

; ---- The screen: VRAM addresses (name table at $0000, 40 a row) --------------------------------------------------
V_SUM1          = 15                    ; row 0
V_SUM2          = 20
V_RAM           = 30
V_PASS          = 40 + 5                ; row 1: 6 digits
V_MISS          = 40 + 18               ; 4
V_NMI           = 40 + 28               ; 2
V_BEAT          = 40 + 32
V_RR            = 80 + 3                ; row 2: 4 digits
V_ZP            = 80 + 11               ; 4
V_ST            = 80 + 19               ; 4
V_SM            = 80 + 27               ; 2
V_CD            = 80 + 33               ; 2
V_SET           = 120 + 5               ; row 3: D7's two digits; D(7-i) at +3i
V_CLR           = 160 + 5               ; row 4
V_LAST          = 22 * 40
V_CRASH         = 23 * 40

; ---- The sums every pass must give, worked out here so the ROM holds them, not RAM -----------------------------------
ZEXA .set 0                             ; ZPREAD: each value $00-$FF, 16 times, in that order. It comes to $00 $00, as
ZEXB .set 0                             ;   it would from any start: 4,096 adds of every value 16 times. So it shows a
                                        ;   wrong carry or value, not a pass that skipped ZPREAD (NOTES.md)
.repeat 256, v
  .repeat 16
    ZEXA .set (ZEXA + v) & $FF
    ZEXB .set (ZEXB + ZEXA) & $FF
  .endrepeat
.endrepeat
SEXA .set 0                             ; STACK: each value $00-$FF once, in order
SEXB .set 0
.repeat 256, v
  SEXA .set (SEXA + v) & $FF
  SEXB .set (SEXB + SEXA) & $FF
.endrepeat

.macro AddSum sa, sb                    ; the checker's AddSum, A = the value
  clc
  adc sa
  sta sa
  clc
  adc sb
  sta sb
.endmacro

.macro PushVal i                        ; as the checker's section 8: PHA, PHX and PHY in turn
.if (i .mod 3) = 0
  lda StackBuf+i
  pha
.elseif (i .mod 3) = 1
  ldx StackBuf+i
  phx
.else
  ldy StackBuf+i
  phy
.endif
.endmacro

.macro PullVal i
.if (i .mod 3) = 0
  pla
.elseif (i .mod 3) = 1
  plx
  txa
.else
  ply
  tya
.endif
  sta StackGot+i
.endmacro

.macro PUTB c                           ; a character to port B
  lda #c
  sta VC_DATA2
.endmacro

.import __KERNEL_LOAD__, __KERNEL_SIZE__

; ==== The kernel: the tests that run from RAM. Its master copy is in ROM at $A100; it runs at $0800 ==================
.segment "KERNEL"
KStart:

; ZPREAD: for each value, for each cell of the block, store it, read it back through a pointer whose high byte is $00,
; and add it to the sum. The read-back is the one the records were in (checker.asm lines 732 and 898).
ZpRead:
  stz PTR+1                             ; the pointer's high byte: on the bus just before each read-back
  stz VAL
ZpVal:
  lda T1
  sta PTR
  lda #16
  sta CNT
ZpCell:
  lda VAL
  sta (PTR)
ZpReadBack:
  lda (PTR)
  cmp VAL
  beq ZpSum
  jsr ZpMiss                            ; returns A = VAL
ZpSum:
  AddSum ZSumA, ZSumB                   ; from RAM: a CLC fetched as SEC shows only here (STEPS.md, 0X at 14:20)
  inc PTR
  dec CNT
  bne ZpCell
  inc VAL
  bne ZpVal
  rts

; STACK: every value once, 16 at a time, through PHA, PHX and PHY and their pulls.
StackTest:
  stz VAL
StRound:
  ldx #0
  lda VAL
@Fill:
  sta StackBuf,x
  inc a
  inx
  cpx #16
  bne @Fill
  PushVal 0
  PushVal 1
  PushVal 2
  PushVal 3
  PushVal 4
  PushVal 5
  PushVal 6
  PushVal 7
  PushVal 8
  PushVal 9
  PushVal 10
  PushVal 11
  PushVal 12
  PushVal 13
  PushVal 14
  PushVal 15
StackPulls:
  PullVal 15
  PullVal 14
  PullVal 13
  PullVal 12
  PullVal 11
  PullVal 10
  PullVal 9
  PullVal 8
  PullVal 7
  PullVal 6
  PullVal 5
  PullVal 4
  PullVal 3
  PullVal 2
  PullVal 1
  PullVal 0
  ldx #0
@Check:
  lda StackGot,x
  cmp StackBuf,x
  beq @Sum
  jsr StMiss                            ; returns A = the value pushed
@Sum:
  AddSum SSumA, SSumB
  inx
  cpx #16
  bne @Check
  lda VAL
  clc
  adc #16
  sta VAL
  beq @Done                             ; the rounds are past a branch's reach, as in the checker
  jmp StRound
@Done:
  rts

  .res $1A5 - (* - KStart), $00         ; unused kernel bytes are BRK

; ROMREADS, $09A5-$09C0: the checker's section 1 byte for byte at its own address (build.sh checks the bytes against
; checker-A.prg and checker-B.prg). Only $09C1 and $09E3 differ.
RomReads:
  lda #$C0
  sta CurPage
RomReadsPage:
  stz $3B
  lda CurPage
  sta $3C
  ldy #0
RomReadsLda:
  lda ($3B),y
RomReadsCmp:
  cmp ($3B),y
  bne @Bad
@Next:
  iny
  bne RomReadsLda
  inc CurPage
  bne RomReadsPage
  rts                                   ; $09C1: the checker added up its chances here
  .res $1E3 - (* - KStart), $00
@Bad:                                   ; $09E3: the checker's record; here, the ROM's handler
  jsr RrMiss
  bra @Next

  .res $200 - (* - KStart), $00

.assert KStart = KRAM, error, "the kernel must run at $0800"
.assert RomReads = $09A5, error, "ROMREADS must sit at the checker's address"
.assert RomReadsLda = $09B3, error, "ROMREADS's lda moved"

; ==== Reset ==========================================================================================================
.segment "CODE"
.assert __KERNEL_LOAD__ = $A100, error, "the kernel's master copy must open the soak's ROM"
.assert __KERNEL_SIZE__ = $200, error, "the kernel must be 512 bytes"

Start:
  sei
  cld
  ldx #$FF
  txs
  ; About half a second at 2 MHz (a second at 1), in registers alone: U3's /RESET is on RESB, so the card resets
  ; with the CPU, and its time to come out of reset isn't documented.
  lda #3
@W1:
  ldy #0
@W2:
  ldx #0
@W3:
  dex
  bne @W3
  dey
  bne @W2
  dec a
  bne @W1

  ; The VDP: registers 0-6 as BIOS 1.6 wrote them (PICOVDP SPEC.md section 15), 7 white on black. 40 x 24 text,
  ; IRQ off, names at $0000, patterns at $0800, where the card puts its own font at every reset (section 7).
  lda VC_REG                            ; a status read resets port A's flip-flop, should the card have missed a reset
  ldx #0
@Reg:
  lda VdpRegs,x
  sta VC_REG
  txa
  ora #$80
  sta VC_REG
  inx
  cpx #8
  bne @Reg
  ; The rest of VRAM is undefined after a reset (section 15): clear the name table, then draw the fixed rows.
  lda #0
  ldy #0
  jsr VWriteAt
  ldx #4
  lda #' '
@Clr:
  ldy #0
@Clr2:
  sta VC_DATA
  dey
  bne @Clr2
  dex
  bne @Clr
  lda #0
  ldy #0
  jsr VWriteAt
  ldx #0
@Tpl:
  lda Template,x
  sta VC_DATA
  inx
  cpx #240
  bne @Tpl

  ; RS: the ROM, $A000-$FFFF, summed twice through a zero-page pointer. Sums that differ are a miss.
  ldx #0
  jsr RomSum
  ldx #2
  jsr RomSum
  lda #V_SUM1
  ldy #0
  jsr VWriteAt
  lda MV0
  jsr PutHex
  lda MV1
  jsr PutHex
  lda #V_SUM2
  ldy #0
  jsr VWriteAt
  lda MV2
  jsr PutHex
  lda MV3
  jsr PutHex
  lda MV0
  cmp MV2
  bne @RsBad
  lda MV1
  cmp MV3
  beq @RsOk
@RsBad:
  stz MADL
  lda #$A0
  sta MADH
  lda #T_RS
  sta MT
  jsr RecordMiss
@RsOk:

  ; BT: $0200-$7FFF with a pattern, then its complement. A BT miss writes BAD; otherwise OK goes up at the end.
  stz T1
  jsr RamCheck
  lda #$FF
  sta T1
  jsr RamCheck
  lda #V_RAM
  jsr VReadAt
  lda VC_DATA
  cmp #'-'
  bne @Shown
  lda #V_RAM
  ldy #0
  jsr VWriteAt
  lda #'O'
  sta VC_DATA
  lda #'K'
  sta VC_DATA
@Shown:
  jsr CopyKernel
  lda #14                               ; so the first pass takes block 0
  sta ZBLK

; ==== The passes =====================================================================================================
PassLoop:
  jsr CodeCheck                         ; CD, then a fresh copy
  stz ZSumA
  stz ZSumB
  stz SSumA
  stz SSumB
  jsr RomReads
  lda ZBLK                              ; the next block; a ZBLK misread as anything above 14 starts again at 0, so the
  inc a                                 ; block can never reach the soak's own cells at $F0
  cmp #15
  bcc @Blk
  lda #0
@Blk:
  sta ZBLK
  tax
  lda ZBases,x
  sta T1
  jsr ZpRead
  jsr StackTest
  jsr CheckSums
  jsr PassDone
  jmp PassLoop

; Blocks of 16 cells: $02-$E1, then $E0-$EF, so every free cell comes round in 15 passes, and every pass reads 16.
ZBases:
  .byte $02, $12, $22, $32, $42, $52, $62, $72, $82, $92, $A2, $B2, $C2, $D2, $E0

PassDone:                               ; PASS up one; the heartbeat turns with its last digit
  ldx #V_PASS+5
  ldy #6
  jsr IncField
  lda #V_PASS+5
  jsr VReadAt
  lda VC_DATA
  cmp #'A'
  bcc @Dec
  sbc #7                                ; 'A'-'F' to $3A-$3F, so the turn runs on from '9'
@Dec:
  and #3
  tax
  lda #V_BEAT
  ldy #0
  jsr VWriteAt
  lda Beat,x
  sta VC_DATA
  rts

Beat:
  .byte $7C, $2F, $2D, $5C              ; | / - \

; CD: the kernel against its master copy, then copied again.
CodeCheck:
  ldx #0
@Lo:
  lda KStart,x
  cmp __KERNEL_LOAD__,x
  beq @LoOk
  ldy #>KRAM
  jsr CdMiss
@LoOk:
  inx
  bne @Lo
@Hi:
  lda KStart+$100,x
  cmp __KERNEL_LOAD__+$100,x
  beq @HiOk
  ldy #>KRAM + 1
  jsr CdMiss
@HiOk:
  inx
  bne @Hi
CopyKernel:
  ldx #0
@Copy:
  lda __KERNEL_LOAD__,x
  sta KStart,x
  lda __KERNEL_LOAD__+$100,x
  sta KStart+$100,x
  inx
  bne @Copy
  rts

; SM: the two sums against the ones worked out above.
CheckSums:
  lda ZSumA
  cmp #ZEXA
  bne @ZBad
  lda ZSumB
  cmp #ZEXB
  beq @Stack
@ZBad:
  lda #<ZSumA
  sta MADL
  lda #>ZSumA
  sta MADH
  lda #ZEXB
  sta MV0
  lda #ZEXA
  sta MV1
  lda ZSumB
  sta MV2
  lda ZSumA
  sta MV3
  lda #T_SM
  sta MT
  jsr RecordMiss
@Stack:
  lda SSumA
  cmp #SEXA
  bne @SBad
  lda SSumB
  cmp #SEXB
  beq @Done
@SBad:
  lda #<SSumA
  sta MADL
  lda #>SSumA
  sta MADH
  lda #SEXB
  sta MV0
  lda #SEXA
  sta MV1
  lda SSumB
  sta MV2
  lda SSumA
  sta MV3
  lda #T_SM
  sta MT
  jsr RecordMiss
@Done:
  rts

; X = 0 or 2: the 16-bit sum of $A000-$FFFF into MV0/MV1 or MV2/MV3, high byte first.
RomSum:
  stz MV0,x
  stz MV1,x
  stz PTR
  lda #$A0
  sta PTR+1
  ldy #0
RsRead:
  lda (PTR),y
  clc
  adc MV1,x
  sta MV1,x
  bcc @NoC
  inc MV0,x
@NoC:
  iny
  bne RsRead
  inc PTR+1
  bne RsRead
  rts

; T1 = $00 or $FF: $0200-$7FFF filled with (address low XOR high XOR T1), then read back. The pattern differs in every
; byte of a page and from page to page, so an address fault shows as well as a cell that doesn't hold.
RamCheck:
  stz PTR
  lda #$02
  sta PTR+1
  ldy #0
@Fill:
  tya
  eor PTR+1
  eor T1
  sta (PTR),y
  iny
  bne @Fill
  inc PTR+1
  bpl @Fill
  lda #$02
  sta PTR+1
@Read:
  lda (PTR),y
  sta MV1
  tya
  eor PTR+1
  eor T1
  cmp MV1
  bne @Bad
@Next:
  iny
  bne @Read
  inc PTR+1
  bpl @Read
  rts
@Bad:
  sta MV0
  sty MADL
  lda PTR+1
  sta MADH
  lda #T_BT
  sta MT
  phy
  jsr RecordMiss
  lda #V_RAM
  ldy #0
  jsr VWriteAt
  lda #'B'
  sta VC_DATA
  lda #'A'
  sta VC_DATA
  lda #'D'
  sta VC_DATA
  ply
  bra @Next

; ==== The miss handlers: each fills in MT, the address and the values, then RecordMiss ===============================
; RR, from $09E3: A = what the lda read, Y = the offset. Y comes back as it was.
RrMiss:
  phx
  sta MV1
  sty MADL
  lda CurPage
  sta MADH
  stz PTR                               ; PTR is free: ZPREAD sets it afresh
  sta PTR+1
  lda (PTR),y                           ; the byte again: what the lda should have read
  sta MV0
  stz MV2
  cmp MV1
  beq @Rec                              ; the lda was right, so the cmp misread
  ldx #$20                              ; D5-D0 in turn: does the page with that bit flipped hold what the lda got? D7 and
@Bit:                                   ; D6 take the page out of the table: into RAM or IO, which hold no fixed byte, or
  txa                                   ; into the soak's own ROM, mostly $00 like the table's filler, which would explain
  eor MADH                              ; every $00 got
  sta PTR+1
  lda (PTR),y
  cmp MV1
  bne @Next
  txa
  ora MV2
  sta MV2                               ; every bit that explains it; one alone is the answer
@Next:
  txa
  lsr a
  tax
  bne @Bit
@Rec:
  lda #T_RR
  sta MT
  jsr RecordMiss
  plx
  rts

; ZP, from ZPREAD: A = what came back from (PTR); VAL was stored.
ZpMiss:
  sta MV1
  lda VAL
  sta MV0
  lda PTR
  sta MADL
  stz MADH
  lda #T_ZP
  sta MT
  jsr RecordMiss
  lda VAL                               ; the sum takes the value stored, so the miss doesn't show again as SM
  rts

; ST, from STACK's check: X = the value's slot, A = the value pulled.
StMiss:
  sta MV1
  lda StackBuf,x
  sta MV0
  phx
  stx MADL
  tsx                                   ; STACK pushed slot 0 at S0, 3 above here (this call, and the PHX)
  txa
  clc
  adc #3
  sec
  sbc MADL
  sta MADL                              ; $0100 + S0 - slot: where the value was
  lda #$01
  sta MADH
  lda #T_ST
  sta MT
  jsr RecordMiss
  plx
  lda StackBuf,x                        ; the sum takes the value pushed
  rts

; CD, from CodeCheck: A = the RAM byte, X = its offset, Y = its page.
CdMiss:
  sta MV1
  stx MADL
  sty MADH
  cpy #>KRAM
  bne @Hi
  lda __KERNEL_LOAD__,x
  bra @Ex
@Hi:
  lda __KERNEL_LOAD__+$100,x
@Ex:
  sta MV0
  lda #T_CD
  sta MT
  jmp RecordMiss

; ==== RecordMiss: MISS up one; the miss's line, written once; its test's count and its bits up. Keeps X and Y. ======
RecordMiss:
  phx
  phy
  stz MSET
  stz MCLR
  ldx MT
  lda TKind,x
  cmp #K_DATA
  bne @NotData
  lda MV0
  eor MV1
  sta MV2                               ; XR
  and MV1
  sta MSET
  lda MV2
  and MV0
  sta MCLR
  bra @Count
@NotData:
  cmp #K_RR
  bne @Count                            ; a sum has no bits
  lda MV0
  cmp MV1
  beq @Count                            ; the cmp misread: what it read isn't known
  lda MV2
  beq @Count                            ; no single page bit explains it
  dec a
  and MV2
  bne @Count                            ; more than one does: which isn't known
  lda MV2
  and MADH
  bne @RrClr
  lda MV2
  sta MSET                              ; the page was read with this bit set
  bra @Count
@RrClr:
  lda MV2
  sta MCLR
@Count:
  ldx #V_MISS+3
  ldy #4
  jsr IncField
  ; The miss number and the pass, from the screen, onto the stack in screen order.
  lda #V_MISS
  jsr VReadAt
  ldy #4
@M:
  lda VC_DATA
  pha
  dey
  bne @M
  lda #V_PASS
  jsr VReadAt
  ldy #6
@P:
  lda VC_DATA
  pha
  dey
  bne @P
  tsx
  stx T0                                ; $0101+T0: PASS's last digit ... $0106 its first; $0107-$010A MISS's
  ; Misses 1-16 take rows 6-21, in order; every later one rewrites row 22.
  lda $010A,x
  cmp #'0'
  bne @Last
  lda $0109,x
  cmp #'0'
  bne @Last
  lda $0108,x
  cmp #'0'
  beq @Low
  cmp #'1'
  bne @Last
  lda $0107,x
  cmp #'0'
  bne @Last
  lda #16
  bra @Row
@Low:
  lda $0107,x
  cmp #'0'
  beq @Last                             ; can't be 0000 once raised; if it were, row 5 is no place for it
  cmp #'A'
  bcc @Dig
  sbc #'A'-10
  bra @Row
@Dig:
  and #$0F
@Row:
  tay
  lda LineHi,y
  pha
  lda LineLo,y
  ply
  jsr VWriteAt
  bra @Body
@Last:
  lda #<V_LAST
  ldy #>V_LAST
  jsr VWriteAt
  ldy #0
@L:
  lda LastText,y
  sta VC_DATA
  iny
  cpy #5
  bne @L
@Body:
  ldx T0
  lda $010A,x
  sta VC_DATA
  lda $0109,x
  sta VC_DATA
  lda $0108,x
  sta VC_DATA
  lda $0107,x
  sta VC_DATA
  jsr Space
  lda MT
  asl a
  tay
  lda TName,y
  sta VC_DATA
  lda TName+1,y
  sta VC_DATA
  jsr Space
  lda MADH
  jsr PutHex
  lda MADL
  jsr PutHex
  jsr Space
  ldy MT
  lda TKind,y
  cmp #K_SUM
  bne @Bytes
  lda MV0                               ; a sum: expected, then got, 16 bits each, in the EX-to-BF columns
  jsr PutHex
  lda MV1
  jsr PutHex
  jsr Space
  lda MV2
  jsr PutHex
  lda MV3
  jsr PutHex
  jsr Space
  jsr Space
  jsr Space
  bra @Pass
@Bytes:
  lda MV0
  jsr PutHex
  jsr Space
  lda MV1
  jsr PutHex
  jsr Space
  ldy MT
  lda TKind,y
  cmp #K_RR
  bne @Xr
  lda MV0
  cmp MV1
  bne @RrBits
  lda #'-'                              ; the lda was right: --
  bra @Two
@RrBits:
  lda MV2
  bne @Xr
  lda #'?'                              ; no single page bit explains it: ??
@Two:
  sta VC_DATA
  sta VC_DATA
  bra @Bf
@Xr:
  lda MV2
  jsr PutHex
@Bf:
  jsr Space
  ldy MT
  lda TBf,y                             ; the byte before: 00 where it's known, -- where not
  sta VC_DATA
  sta VC_DATA
  jsr Space
@Pass:
  ldx T0
  lda $0106,x
  sta VC_DATA
  lda $0105,x
  sta VC_DATA
  lda $0104,x
  sta VC_DATA
  lda $0103,x
  sta VC_DATA
  lda $0102,x
  sta VC_DATA
  lda $0101,x
  sta VC_DATA
  txa                                   ; drop the ten digits
  clc
  adc #10
  tax
  txs
  ; The test's count, then its bits.
  ldx MT
  ldy TCntW,x
  beq @NoCount
  lda TCnt,x
  tax
  jsr IncField
@NoCount:
  ldx #0                                ; D7 first
@Bit:
  phx
  asl MSET
  bcc @NoSet
  lda BitLast,x
  tax
  ldy #2
  jsr IncField
@NoSet:
  plx
  phx
  asl MCLR
  bcc @NoClr
  lda BitLast,x
  clc
  adc #40
  tax
  ldy #2
  jsr IncField
@NoClr:
  plx
  inx
  cpx #8
  bne @Bit
  ply
  plx
  rts

TName:
  .byte "RRZPSTSMCDRSBT"
TKind:
  .byte K_RR, K_DATA, K_DATA, K_SUM, K_DATA, K_SUM, K_DATA
TBf:                                    ; RR's pointer low byte and ZPREAD's pointer high byte are $00
  .byte '0', '0', '-', '-', '-', '-', '-'
TCnt:                                   ; the last digit of each test's count on row 2; RS and BT have none there
  .byte V_RR+3, V_ZP+3, V_ST+3, V_SM+1, V_CD+1, 0, 0
TCntW:
  .byte 4, 4, 4, 2, 2, 0, 0
BitLast:                                ; row 3's last digit for D7 ... D0
  .repeat 8, i
    .byte V_SET + 1 + 3 * i
  .endrepeat
LineLo:                                 ; miss n's row, 5 + n
  .repeat 17, i
    .byte <((5 + i) * 40)
  .endrepeat
LineHi:
  .repeat 17, i
    .byte >((5 + i) * 40)
  .endrepeat
LastText:
  .byte "LAST "

; ==== The screen, through port A =====================================================================================
; X = the VRAM address of a count's last digit (all counts are below $100), Y = its width. The count goes up by one in
; place, read back and written; a count of all F stays, so it never wraps round to look small.
IncField:
  stx T0
  tya                                   ; the first digit: T0 - Y + 1
  eor #$FF
  sec
  adc T0
  inc a
  jsr VReadAt
@Full:
  lda VC_DATA
  cmp #'F'
  bne @Room
  dey
  bne @Full
  rts
@Room:
  ldx T0
@Digit:
  txa
  jsr VReadAt
  lda VC_DATA
  cmp #'F'
  bne @Up
  txa                                   ; F: 0, and carry into the digit on the left (one below F is there)
  ldy #0
  jsr VWriteAt
  lda #'0'
  sta VC_DATA
  dex
  bra @Digit
@Up:
  cmp #'9'
  bne @Inc
  lda #'A'-1
@Inc:
  inc a
  pha
  txa
  ldy #0
  jsr VWriteAt
  pla
  sta VC_DATA
  rts

VReadAt:                                ; A = a VRAM address below $100: port A reads from there
  sta VC_REG
VReadCmd:
  stz VC_REG                            ; %00aaaaaa: read, and prefetch
  rts

VWriteAt:                               ; A = low byte, Y = high byte: port A writes from there
  sta VC_REG
  tya
  ora #$40
  sta VC_REG
  rts

PutHex:                                 ; A as two hex digits to port A. Keeps X and Y.
  pha
  lsr a
  lsr a
  lsr a
  lsr a
  jsr @Nib
  pla
@Nib:
  and #$0F
  ora #'0'
  cmp #'9'+1
  bcc @Put
  adc #6                                ; C is set: + 7
@Put:
  sta VC_DATA
  rts

Space:
  lda #' '
  sta VC_DATA
  rts

VdpRegs:
  .byte $00, $D0, $00, $00, $01, $00, $00, $F1

.macro ROW s
  .byte s
  .res 40 - .strlen(s), ' '
.endmacro

Template:                               ; rows 0-5
.if PAGES
  ROW "RAMSOAK 1P SUM ---- ----  RAM --"
.else
  ROW "RAMSOAK 1  SUM ---- ----  RAM --"
.endif
  ROW "PASS 000000  MISS 0000  NMI 00  |"
  ROW "RR 0000 ZP 0000 ST 0000 SM 00 CD 00"
  ROW "0>1  00 00 00 00 00 00 00 00   D7..D0"
  ROW "1>0  00 00 00 00 00 00 00 00   D7..D0"
  ROW "#    T  ADDR EX GT XR BF PASS"

; ==== NMI: counted on screen through port B, then returned from. Registers and the stack only ======================
OnNmi:
  pha
  phx
  lda VC_REG2                           ; a status read resets port B's flip-flop
  lda #V_NMI
  sta VC_REG2
  stz VC_REG2
  ldx VC_DATA2                          ; X = the high digit
  lda VC_DATA2                          ; A = the low digit
  cmp #'F'
  bne @Low
  cpx #'F'
  beq @Done                             ; FF: the count stops
  cpx #'9'
  bne @Hi
  ldx #'A'-1
@Hi:
  inx
  lda #'0'
  bra @Put
@Low:
  cmp #'9'
  bne @Up
  lda #'A'-1
@Up:
  inc a
@Put:
  pha
  lda #V_NMI
  sta VC_REG2
  lda #$40
  sta VC_REG2
  stx VC_DATA2
  pla
  sta VC_DATA2
@Done:
  plx
  pla
  rti

; ==== BRK and IRQ: interrupts are off for good, so either is a crash. Row 23 says which and where, then STP ==========
OnIrq:
  lda VC_REG2                           ; resets port B's flip-flop
  lda #<V_CRASH
  sta VC_REG2
  lda #>V_CRASH | $40
  sta VC_REG2
  tsx
  lda $0101,x                           ; P as pushed: B set by BRK, clear for IRQ
  and #$10
  beq @Irq
  PUTB 'B'
  PUTB 'R'
  PUTB 'K'
  sec                                   ; BRK pushed its own address + 2
  lda $0102,x
  sbc #2
  tay
  lda $0103,x
  sbc #0
  bra @At
@Irq:
  PUTB 'I'
  PUTB 'R'
  PUTB 'Q'
  ldy $0102,x                           ; where the IRQ came in
  lda $0103,x
@At:
  pha
  PUTB ' '
  PUTB 'A'
  PUTB 'T'
  PUTB ' '
  pla
  jsr HexB
  tya
  jsr HexB
  PUTB ' '
  PUTB 'P'
  PUTB '='
  lda $0101,x
  jsr HexB
CrashStop:
  .byte $DB                             ; STP: J18 or the power restarts it
  bra CrashStop

HexB:                                   ; A as two hex digits to port B. Keeps X and Y.
  pha
  lsr a
  lsr a
  lsr a
  lsr a
  jsr @Nib
  pla
@Nib:
  and #$0F
  ora #'0'
  cmp #'9'+1
  bcc @Put
  adc #6
@Put:
  sta VC_DATA2
  rts

; ==== $C000-$FFF9: ROMREADS's targets. A data table, never executed ===================================================
.segment "TABLE"
.if PAGES
  .repeat $3F, p
    .res 256, $C0 + p                   ; each byte its own page number
  .endrepeat
  .res $FA, $FF
.else
  .incbin "bios-2.2.0.bin", $4000, $3FFA ; BIOS 2.2.0, as section 1 read it on 0X (checker/build, pinned by build.sh)
.endif

.segment "VECTORS"
  .word OnNmi, Start, OnIrq
