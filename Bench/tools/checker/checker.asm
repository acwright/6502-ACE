; buildup/checker/checker.asm: the build-up checker, version BU2 (DESIGN.md). One program, run unchanged at every
; step of BUILDUP.md. Assemble with --asm-define SEED=$xxxx (seed A or B); the proof builds add INJECT=n.
;
; It saves zero page, turns interrupts off, catches BRK and NMI, and runs PASSES passes. Each pass runs the core
; sections (1-8, the same bus traffic at every step), then a read-back section for each part the BIOS found
; (10-14), then FLOW-ROM (9), whose misreads can crash the machine, so it goes last, between a '*' and a '.'.
;
; Output goes straight to the ACIA. Every line ends with "~hh", the 8-bit sum of the line's bytes before the '~',
; so the host can tell a damaged line. The pass markers '*' and '.' stand between lines and aren't summed.
;
;   CHECKER BU2                      banner
;   S ssss H hh Q qqqq               seed, the BIOS's HW_PRESENT, passes
;   K0 kkkk                          16-bit sum of the program as loaded ($0800 to its end), before anything runs
;   M aaaa cccc aaaa cccc t          sums of $A000-$BFFF and of $C000-$FFFF, read twice; t is the FLOW pads used:
;                                    A (all: $C000-$FFFF holds the BIOS) or K (the Kernal's only: a cart is in)
;   P pppp tttttttt                  every 128 passes: passes done, mismatches so far
;   *  .                             one each per pass, either side of FLOW-ROM
;   C ss cccccccc ffffffff bbaa      per section: chances, mismatches, Fletcher sum (B, A) of the values read
;   F nnnn                           times the CF card wasn't ready for section 12
;   N nnnn                           NMIs taken (none are expected)
;   R ss pppp aaaa v1 v2 v3 bb oo    per mismatch, at most 400: see Record
;   K1 kkkk                          the same sum at the end (the oracle's, if nothing was corrupted)
;   T tttttttt                       total mismatches
;   !                                done: back to BASIC or the loader cart
;   X ss pppp aaaa                   instead, after a BRK: the section, the pass and the BRK's address. Then it halts.

.setcpu "65C02"
.include "machine.inc"                  ; BasicStub (10 SYS 2060), SC_STATUS, VC_DATA2, VC_REG2, DONE_MARK

.ifndef SEED
SEED = $ACE1
.endif
.ifndef PASSES
PASSES = 2048
.endif
.ifndef INJECT
INJECT = 0
.endif
.ifndef INJ_PASS                        ; the FLOW sweep (INJECT = 99): OR INJ_OR into the high byte of the pad of
INJ_PASS = 1                            ; FLOW-ROM's iteration INJ_CNT (64 is the first) in pass INJ_PASS
.endif
.ifndef INJ_CNT
INJ_CNT = 64
.endif
.ifndef INJ_OR
INJ_OR = 0
.endif
.assert SEED <> 0, error, "SEED must not be 0"
.assert PASSES > 0 .and PASSES < $8000, error, "PASSES out of range"
.define DEVSEED(n) ((SEED ^ ($5A3C + (n) * $1111)) & $FFFF)
.assert DEVSEED(0) <> 0 .and DEVSEED(1) <> 0 .and DEVSEED(2) <> 0 .and DEVSEED(3) <> 0 .and DEVSEED(4) <> 0, error, "a device seed is 0"

; ---- The machine (BIOS 2.2.0) ----------------------------------------------------------------------------------
BRK_PTR         := $0302                ; the Kernal's IRQ handler jumps through it on a BRK
NMI_PTR         := $0304
HW_PRESENT      := $030D
IO_MODE         := $0306                ; bit 0: 1 = serial console; bit 1, with a video console: mirror to serial
IO_MIRROR       = %00000010
HW_RAM_L        = %00000001
HW_RTC          = %00000100
HW_CF           = %00001000
HW_VIA          = %00100000
HW_VID          = %10000000
SC_DATA         := $9000
SC_TDRE         = %00010000
VIA_T1LL        := $9406                ; the VIA at IO6 ($9400)
VIA_T1LH        := $9407
RTC_CTRL_B      := $880F
RTC_BME         = %00100000
RTC_RAM_ADDR    := $8810
RTC_RAM_DATA    := $8813
CF_SECT_CNT     := $8C02                ; $8C02-$8C05: sector count, LBA 0-2
CF_STATUS       := $8C07
BANK0_LATCH     := $83FF                ; window 0 ($8000-$83FF): a write to its last byte loads the bank latch

; ---- Memory ----------------------------------------------------------------------------------------------------
RECBUF          = $2800                 ; MAXREC records of RECSIZE bytes: $2800-$379F
RECSIZE         = 10
MAXREC          = 400
ZPSAVE          = $3800
VARS            = $3900                 ; $3900-$3AFF, cleared at the start
JXTAB           = $3B00                 ; $3B00-$3C00: FLOW-ROM's JMP (a,X) table
PATT_FIRST      = $40                   ; $4000-$7FFF hold the pattern, Sbox[offset ^ Sbox[page]] ^ K; the read
PATT_END        = $80                   ; sections read $4000-$5FFF, and a read sent astray can land anywhere in it
SCRATCH         = $6000                 ; $6000-$7FFF: RMW and WRITE targets, each put back to the pattern after

Chances         = VARS                  ; 16 x 4: one per section
Fails           = VARS + $40            ; 16 x 4
SumA            = VARS + $80            ; 16
SumB            = VARS + $90            ; 16
Total           = VARS + $A0            ; 4
RecN            = VARS + $A4            ; 2
Pass            = VARS + $A6            ; 2
K               = VARS + $A8            ; the RAM pattern's constant
StartSum        = VARS + $A9            ; 2
EndSum          = VARS + $AB            ; 2
SpSave          = VARS + $AD
CurPage         = VARS + $AE
RecAddr         = VARS + $B0            ; 2
RecV1           = VARS + $B2
RecV2           = VARS + $B3
RecV3           = VARS + $B4
RecBefore       = VARS + $B5
RecOp           = VARS + $B6
RecSec          = VARS + $B7
ViaSave         = VARS + $B8            ; 2
CtrlB           = VARS + $BA
Expect          = VARS + $BC
Mode            = VARS + $BD
Idx             = VARS + $BE
Val             = VARS + $BF
Addr            = VARS + $C0            ; 2
Mask            = VARS + $C2
Carry           = VARS + $C3
Op              = VARS + $C4
Hi              = VARS + $C5
Lo              = VARS + $C6
RecT            = VARS + $C7            ; 2
CfNotReady      = VARS + $C9            ; 2
Old             = VARS + $CB
IdxY            = VARS + $CC
Off             = VARS + $CD
Bank            = VARS + $CE
StackBuf        = VARS + $D0            ; 16
StackGot        = VARS + $E0            ; 16
VEC             = VARS + $F0            ; 2: FLOW-ROM's JMP (ind) vector
DevSeeds        = VARS + $100           ; 5 x 2: one generator per device section, so a section's values don't
DEV_VIA         = 0                     ;   depend on which other parts are fitted
DEV_RTC         = 2
DEV_CF          = 4
DEV_VDP         = 6
DEV_BANK        = 8
HwMask          = VARS + $110           ; HW_PRESENT, copied once at the start
LineSum         = VARS + $111
LineOut         = VARS + $112
NmiCount        = VARS + $113           ; 2
BrkSave         = VARS + $115           ; 2
NmiSave         = VARS + $117           ; 2
CurSec          = VARS + $119
RomSums         = VARS + $11A           ; 8: $A000-$BFFF, $C000-$FFFF, then both again
PadSel          = VARS + $122           ; 'A' or 'K'
FlA             = VARS + $123           ; FLOW-ROM: the registers going in
FlX             = VARS + $124
FlY             = VARS + $125
FlC             = VARS + $126
ExpP            = VARS + $127           ; ... what PHP should push on the way back, and the stack pointer
ExpS            = VARS + $128
GotA            = VARS + $129           ; ... and what came back
GotX            = VARS + $12A
GotY            = VARS + $12B
GotP            = VARS + $12C
GotS            = VARS + $12D
Shape           = VARS + $12E
PadM1           = VARS + $12F           ; 2: the pad's address - 1, for RTS
InjDone         = VARS + $131           ; proof builds only
InjOn           = VARS + $132
InjCount        = VARS + $133
IoSave          = VARS + $134           ; IO_MODE as the BIOS left it (bu.mjs checks no two variables overlap)

; Zero page: $F0-$FF are the checker's own. PickZ chooses pointers and targets in $02-$EE.
RC              = $F0                   ; the core generator (2): sections 2-9, the same at every step
PADL            = $F2                   ; 2: the FLOW pads' low bytes (PadsAllLo or PadsKerLo)
V1              = $F4
V2              = $F5
V3              = $F6
TMP             = $F7
PTR             = $F8                   ; 2
PTR2            = $FA                   ; 2: Record's
CNT             = $FC
ZI              = $FD
PADH            = $FE                   ; 2: ... and their high bytes

.macro AddSum n                         ; A = a value read: Fletcher sum of section n
  clc
  adc SumA+n
  sta SumA+n
  clc
  adc SumB+n
  sta SumB+n
.endmacro

.macro AddChances n, c                  ; Chances[n] += c (16-bit constant)
  clc
  lda Chances+n*4
  adc #<(c)
  sta Chances+n*4
  lda Chances+n*4+1
  adc #>(c)
  sta Chances+n*4+1
  lda Chances+n*4+2
  adc #0
  sta Chances+n*4+2
  lda Chances+n*4+3
  adc #0
  sta Chances+n*4+3
.endmacro

.macro RunSec n, label                  ; the section number, for the X line, then the section
  lda #n
  sta CurSec
  jsr label
.endmacro

.segment "CODE"
ProgStart:
  BasicStub

; ==== Entry, at $080C: from BASIC's SYS 2060 or the loader cart's JSR ============================================
Start:
  php
  sei
  cld
  ldx #0
@SaveZp:
  lda $00,x
  sta ZPSAVE,x
  inx
  bne @SaveZp
  txa                                   ; X and A are 0
@Clear:
  sta VARS,x
  sta VARS+$100,x
  inx
  bne @Clear
  tsx                                   ; after the clear: SpSave is in VARS
  stx SpSave
  jsr CodeSum                           ; K0: the program as loaded, before anything is patched
  sta StartSum
  stx StartSum+1
  lda HW_PRESENT
  sta HwMask
  lda IO_MODE                           ; whatever the BIOS or BASIC prints after a crash reaches serial, video or
  sta IoSave                            ; not: a serial console stays one, a video console is mirrored
  ora #IO_MIRROR
  sta IO_MODE
  lda BRK_PTR                           ; catch BRK and NMI for the run
  sta BrkSave
  lda BRK_PTR+1
  sta BrkSave+1
  lda NMI_PTR
  sta NmiSave
  lda NMI_PTR+1
  sta NmiSave+1
  lda #<OnNmi
  sta NMI_PTR
  lda #>OnNmi
  sta NMI_PTR+1
  lda #<OnBrk
  sta BRK_PTR
  lda #>OnBrk
  sta BRK_PTR+1
  lda #<SEED
  sta RC
  lda #>SEED
  sta RC+1
.repeat 5, n
  lda #<DEVSEED(n)
  sta DevSeeds+n*2
  lda #>DEVSEED(n)
  sta DevSeeds+n*2+1
.endrepeat
  lda #<SEED
  eor #$A5
  sta K
  jsr FillPattern
  ldx #0
  jsr RomSum
.if INJECT = 17
  inc RomSums
.endif
  ldx #4
  jsr RomSum
  jsr ChoosePads
  jsr DeviceInit
  jsr Header
PassLoop:
  cld
  RunSec 1, SecRomreads
  RunSec 2, SecPtrRom
  RunSec 3, SecPtrRam
  RunSec 4, SecOpndRom
  RunSec 5, SecOpndRam
  RunSec 6, SecRmw
  RunSec 7, SecWrite
  RunSec 8, SecStack
  RunSec 10, SecVia
  RunSec 11, SecRtc
  RunSec 12, SecCf
  RunSec 13, SecVdp
  RunSec 14, SecBank
  lda #9
  sta CurSec
  lda #'*'                              ; a run whose markers end on this crashed in FLOW-ROM
  jsr TxRaw
  jsr SecFlow
  stz CurSec                            ; 0: outside the sections (markers, progress, header and report)
  lda #'.'
  jsr TxRaw
  inc Pass
  bne @NoHi
  inc Pass+1
@NoHi:
  lda Pass
  and #$7F
  bne @NoProgress
  jsr Progress
@NoProgress:
  lda Pass
  cmp #<PASSES
  bne @More
  lda Pass+1
  cmp #>PASSES
  beq @Finished
@More:
  jmp PassLoop
@Finished:
  stz CurSec
  jsr DeviceFinish
.if INJECT = 18
  lda StackSub+1                        ; a code byte changed after the last pass: only K1 can see it
  eor #$01
  sta StackSub+1
.endif
  jsr CodeSum
  sta EndSum
  stx EndSum+1
  jsr Report
  lda IoSave
  sta IO_MODE
.if INJECT = 28
  jsr Inj28
.endif
  lda BrkSave
  sta BRK_PTR
  lda BrkSave+1
  sta BRK_PTR+1
  lda NmiSave
  sta NMI_PTR
  lda NmiSave+1
  sta NMI_PTR+1
  ldx SpSave
  txs
  ldx #0
@RestZp:
  lda ZPSAVE,x
  sta $00,x
  inx
  bne @RestZp
  plp
  rts

; ==== 1 ROMREADS: the old romreads loop, unchanged ===============================================================
SecRomreads:
  lda #$C0
  sta CurPage
@Page:
  stz $3B
  lda CurPage
  sta $3C
  ldy #0
@Scan:
  lda ($3B),y
.if INJECT = 5
  jsr Inj5
.endif
  cmp ($3B),y
  bne @Bad
@Next:
  iny
  bne @Scan
  inc CurPage
  bne @Page
  AddChances 1, 32768
  rts
@Bad:
  sta RecV1                             ; the lda's value; the cmp's isn't kept (V2 reads 00)
  lda ($3B),y
  sta RecV3
  stz RecV2
  lda CurPage
  sta RecAddr+1
  sty RecAddr
  stz RecBefore
  lda #$B1
  sta RecOp
  lda #1
  jsr Record
  bra @Next

; ==== 2 PTR-ROM, 3 PTR-RAM: (zp),Y, (zp,X) and (zp), with a seeded pointer address, low byte, index and page ======
SecPtrRom:
  stz CNT                               ; 256
@It:
  jsr PtrSetup
  jsr PickRomPage
  sta Hi
  jsr SetPtr
  jsr PtrRead
.if INJECT = 1
  jsr Inj1
.endif
.if INJECT = 6
  jsr Inj6
.endif
  lda V1
  cmp V2
  beq @Sum
  lda #2
  jsr PtrBad
@Sum:
  lda V1
  AddSum 2
  dec CNT
  bne @It
  AddChances 2, 512
  rts

SecPtrRam:
  lda #128
  sta CNT
@It:
.if INJECT = 12
  jsr Inj12
.endif
  jsr PtrSetup
  jsr RngCore
  lda RC
  and #$1F
  ora #PATT_FIRST
  sta Hi
  jsr SetPtr
  jsr PtrRead
.if INJECT = 2
  jsr Inj2
.endif
.if INJECT = 22
  jsr Inj22
.endif
  ldx Hi
  lda Off
  jsr PattAt
  cmp V1
  bne @Bad
  cmp V2
  beq @Sum
@Bad:
  lda #3
  jsr PtrBad
@Sum:
  lda V1
  AddSum 3
  dec CNT
  bne @It
  AddChances 3, 256
  rts

PtrSetup:                               ; the mode (Op), the pointer's address (ZI) and low byte (Lo), X, Y, and Off
  jsr RngCore
  lda RC
  jsr PickZ
  sta ZI
  lda RC+1
  sta Lo                                ; the pointer's low byte: on the bus just before its high byte
  jsr RngCore
  lda RC
  and #3
  tax
  lda PtrOps,x
  sta Op
  lda RC+1
  sta Idx                               ; X, for (zp,X)
  lda Lo
  eor #$FF
  and RC+1
  sta IdxY                              ; Y, for (zp),Y: RC+1 with Lo's one bits cleared, so Lo + Y never carries
  lda Lo
  ldx Op
  cpx #$B1
  bne @Flat
  ora IdxY
@Flat:
  sta Off                               ; the offset in the page the read lands on
  rts

PtrOps:   .byte $B1, $B1, $A1, $B2      ; LDA (zp),Y (twice as often), (zp,X), (zp)

SetPtr:                                 ; (ZI) = Lo, Hi; patch the three reads' opcode and operand
  ldx ZI
  lda Lo
  sta $00,x
  lda Hi
  sta $01,x
  lda Op
  sta P_L1
  sta P_L2
  sta P_L3
  lda ZI
  ldx Op
  cpx #$A1
  bne @Opnd
  sec
  sbc Idx                               ; (zp,X): the operand is ZI - X, so ZI is where it looks
@Opnd:
  sta P_L1+1
  sta P_L2+1
  sta P_L3+1
  rts

PtrRead:                                ; the pair, with X and Y set
  ldx Idx
  ldy IdxY
  jmp PtrPair

PtrBad:                                 ; A = section
  pha
  ldx Idx
  ldy IdxY
  jsr PtrOne                            ; V3: a third read
  lda Off
  sta RecAddr
  lda Hi
  sta RecAddr+1
  lda Lo
  sta RecBefore
  lda Op
  sta RecOp
  pla
  jmp RecordV

; ==== 4 OPND-ROM, 5 OPND-RAM: absolute reads whose operand the checker writes into its own code ==================
SecOpndRom:
  stz CNT                               ; 256
@It:
  jsr OpndSetup
  jsr PickRomPage
  sta Hi
  jsr SetOpnd
.if INJECT = 3
  jsr Inj3
.endif
  ldx Idx
  ldy Idx
  jsr OpndPair
  lda V1
  cmp V2
  beq @Sum
  lda #4
  jsr OpndBad
@Sum:
  lda V1
  AddSum 4
  dec CNT
  bne @It
  AddChances 4, 512
.if INJECT = 19
  jsr Inj19
.endif
  rts

SecOpndRam:
  lda #128
  sta CNT
@It:
.if INJECT = 21
  jsr Inj21
.endif
  jsr OpndSetup
  lda RC+1
  and #$1F
  ora #PATT_FIRST
  sta Hi
  jsr SetOpnd
  ldx Idx
  ldy Idx
  jsr OpndPair
.if INJECT = 7
  jsr Inj7
.endif
.if INJECT = 23
  jsr Inj23
.endif
  jsr OpndOff
  ldx Hi
  jsr PattAt
  cmp V1
  bne @Bad
  cmp V2
  beq @Sum
@Bad:
  lda #5
  jsr OpndBad
@Sum:
  lda V1
  AddSum 5
  dec CNT
  bne @It
  AddChances 5, 256
  rts

OpndSetup:                              ; Op, Lo and Idx from the generator; leaves RC+1 for the page
  jsr RngCore
  lda RC
  and #3
  tax
  lda OpndOps,x
  sta Op
  lda RC+1
  sta Lo                                ; the operand's low byte: on the bus just before its high byte
  jsr RngCore
  lda Lo
  eor #$FF
  and RC
  sta Idx                               ; never carries into the next page
  rts

OpndOps:  .byte $AD, $BD, $B9, $BD      ; LDA abs, abs,X, abs,Y, abs,X

OpndOff:                                ; A = the offset in the page the patched read used
  lda Lo
  ldx Op
  cpx #$AD
  beq @Abs
  ora Idx
@Abs:
  rts

SetOpnd:
  lda Op
  sta O_M1
  sta O_M2
  sta O_M3
  lda Lo
  sta O_M1+1
  sta O_M2+1
  sta O_M3+1
  lda Hi
  sta O_M1+2
  sta O_M2+2
  sta O_M3+2
  rts

OpndBad:                                ; A = section
  pha
  ldx Idx
  ldy Idx
  jsr OpndOne
  jsr OpndOff
  sta RecAddr
  lda Hi
  sta RecAddr+1
  lda Lo
  sta RecBefore
  lda Op
  sta RecOp
  pla
  jmp RecordV

; ==== 6 RMW: INC DEC ASL LSR ROL ROR TSB TRB on zero page and absolute =============================================
SecRmw:
  lda #128
  sta CNT
@It:
  jsr RngCore
  lda RC
  and #7
  sta Mode
  lda RC
  and #$10
  sta Carry                             ; 0 or $10: the carry going in
  lda RC+1
  sta Mask                              ; TSB and TRB's mask
  lda RC
  and #$08
  sta TMP                               ; 0: zero page, else absolute
  jsr RngCore
  lda RC
  sta Val
  lda TMP
  bne @Abs
  lda RC+1
  jsr PickZ
  sta Addr
  stz Addr+1
  ldx Mode
  lda RmwZp,x
  sta R_OP
  lda Addr
  sta R_OP+1
  lda #$EA                              ; NOP fills the third byte
  sta R_OP+2
  bra @Go
@Abs:
  lda RC+1
  sta Addr
  jsr RngCore
  lda RC
  and #$1F
  ora #>SCRATCH
  sta Addr+1
  ldx Mode
  lda RmwAbs,x
  sta R_OP
  lda Addr
  sta R_OP+1
  lda Addr+1
  sta R_OP+2
@Go:
  lda Addr
  sta PTR
  lda Addr+1
  sta PTR+1
  jsr RmwExpect
  lda Expect                            ; an operation that leaves its target as it was can't show it was lost:
  cmp Val                               ; draw another
  bne @Changes
  jmp @It
@Changes:
  lda Val
  sta (PTR)
.if INJECT = 24
  jsr Inj24
.endif
.if INJECT = 8
  jsr Inj8
  bcs @Lost
.endif
  lda Carry
  cmp #$10                              ; C = 1 when Carry is $10
  lda Mask                              ; TSB and TRB use A; LDA leaves C alone
  jsr RmwOp
@Lost:
  lda (PTR)
  sta V1
  cmp Expect
  beq @Sum
  lda (PTR)
  sta RecV3
  lda V1
  sta RecV1
  lda Expect
  sta RecV2
  lda Addr
  sta RecAddr
  lda Addr+1
  sta RecAddr+1
  lda Val
  sta RecBefore
  lda R_OP
  sta RecOp
  lda #6
  jsr Record
@Sum:
  lda V1
  AddSum 6
  jsr Restore
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 6, 128
  rts

RmwZp:    .byte $E6, $C6, $06, $46, $26, $66, $04, $14  ; INC DEC ASL LSR ROL ROR TSB TRB zp
RmwAbs:   .byte $EE, $CE, $0E, $4E, $2E, $6E, $0C, $1C  ; the same, abs

RmwExpect:                              ; Expect = Mode applied to Val, with Carry and Mask
  ldx Mode
  lda Val
  cpx #0
  bne @1
  inc a
  bra @Out
@1:
  cpx #1
  bne @2
  dec a
  bra @Out
@2:
  cpx #2
  bne @3
  asl a
  bra @Out
@3:
  cpx #3
  bne @4
  lsr a
  bra @Out
@4:
  cpx #4
  bne @5
  asl a
  ldx Carry
  beq @Out
  ora #$01
  bra @Out
@5:
  cpx #5
  bne @6
  lsr a
  ldx Carry
  beq @Out
  ora #$80
  bra @Out
@6:
  cpx #6
  bne @7
  ora Mask
  bra @Out
@7:
  lda Mask
  eor #$FF
  and Val
@Out:
  sta Expect
  rts

; ==== 7 WRITE: STA, STX, STY and STZ in all 18 of their modes, each read back =====================================
K_ABS           = 0                     ; the operand is the target
K_ABSI          = 1                     ; abs,X or abs,Y: the operand is the target - Idx
K_PZY           = 2                     ; (zp),Y: (ZI) = the target - Idx
K_PZX           = 3                     ; (zp,X): (ZI) = the target, the operand ZI - Idx
K_PZ            = 4                     ; (zp): (ZI) = the target
K_ZP            = 5                     ; zp: the target is ZI
K_ZPI           = 6                     ; zp,X or zp,Y: the target is ZI, the operand ZI - Idx
REG_A           = 0
REG_X           = 1
REG_Y           = 2
REG_Z           = 3

SecWrite:
  lda #128
  sta CNT
@It:
@Mode:
  jsr RngCore
  lda RC+1
  and #$1F
  cmp #18
  bcs @Mode
  sta Mode
  lda RC
  sta Val
  jsr RngCore
  lda RC
  sta Idx
  lda RC+1
  jsr PickZ
  sta ZI
  jsr RngCore
  ldx Mode
  lda WrKind,x
  cmp #K_ZP
  bcc @Abs
  lda ZI                                ; zero-page modes: the target is ZI itself
  sta Addr
  stz Addr+1
  bra @Target
@Abs:
  lda RC
  sta Addr
  lda RC+1
  and #$1F
  ora #>SCRATCH
  sta Addr+1
@Target:
  lda WrReg,x
  cmp #REG_Z
  bne @NotZ
  stz Val                               ; STZ stores 0
@NotZ:
  lda Addr
  sta PTR
  lda Addr+1
  sta PTR+1
  lda Val
  eor #$FF
  sta (PTR)                             ; the complement first: a lost write reads back with every bit wrong
  jsr SetWrite
.if INJECT = 4
  jsr Inj4
  bcs @Skip
.endif
  ldx Mode
  lda WrReg,x
  ldx Idx
  ldy Idx
  cmp #REG_X
  bne @NotX
  ldx Val                               ; STX stores X
@NotX:
  cmp #REG_Y
  bne @NotY
  ldy Val                               ; STY stores Y
@NotY:
  lda Val
  jsr WrOp
@Skip:
  lda (PTR)
  sta V1
  cmp Val
  beq @Sum
  lda (PTR)
  sta RecV3
  lda V1
  sta RecV1
  lda Val
  sta RecV2
  lda Addr
  sta RecAddr
  lda Addr+1
  sta RecAddr+1
  lda Idx
  sta RecBefore
  lda W_OP
  sta RecOp
  lda #7
  jsr Record
@Sum:
  lda V1
  AddSum 7
  jsr Restore
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 7, 128
  rts

SetWrite:                               ; patch W_OP for Mode: Addr is the target, Idx the index, ZI the pointer
  ldx Mode
  lda WrOps,x
  sta W_OP
  lda #$EA                              ; a NOP fills the third byte of a two-byte store
  sta W_OP+2
  lda WrKind,x
  tax
  cpx #K_ABS
  bne @1
  lda Addr
  sta W_OP+1
  lda Addr+1
  sta W_OP+2
  rts
@1:
  cpx #K_ABSI
  bne @2
  sec
  lda Addr
  sbc Idx
  sta W_OP+1
  lda Addr+1
  sbc #0
  sta W_OP+2
  rts
@2:
  cpx #K_PZY
  bne @3
  ldx ZI
  sec
  lda Addr
  sbc Idx
  sta $00,x
  lda Addr+1
  sbc #0
  sta $01,x
  lda ZI
  sta W_OP+1
  rts
@3:
  cpx #K_PZX
  bne @4
  ldx ZI
  lda Addr
  sta $00,x
  lda Addr+1
  sta $01,x
  sec
  lda ZI
  sbc Idx
  sta W_OP+1
  rts
@4:
  cpx #K_PZ
  bne @5
  ldx ZI
  lda Addr
  sta $00,x
  lda Addr+1
  sta $01,x
  lda ZI
  sta W_OP+1
  rts
@5:
  cpx #K_ZP
  bne @6
  lda ZI
  sta W_OP+1
  rts
@6:                                     ; K_ZPI
  sec
  lda ZI
  sbc Idx
  sta W_OP+1
  rts

;         STA: abs   abs,X  abs,Y  (zp),Y (zp,X) (zp)   STX abs STY abs STZ abs STZ abs,X
;         STA zp     zp,X   STX zp zp,Y   STY zp zp,X   STZ zp  zp,X
WrOps:    .byte $8D,   $9D,   $99,   $91,   $81,   $92,   $8E,    $8C,    $9C,    $9E
          .byte $85,   $95,   $86,   $96,   $84,   $94,   $64,    $74
WrKind:   .byte K_ABS, K_ABSI, K_ABSI, K_PZY, K_PZX, K_PZ, K_ABS, K_ABS, K_ABS, K_ABSI
          .byte K_ZP,  K_ZPI, K_ZP,  K_ZPI, K_ZP,  K_ZPI, K_ZP,   K_ZPI
WrReg:    .byte REG_A, REG_A, REG_A, REG_A, REG_A, REG_A, REG_X,  REG_Y,  REG_Z,  REG_Z
          .byte REG_A, REG_A, REG_X, REG_X, REG_Y, REG_Y, REG_Z,  REG_Z

; ==== 8 STACK: PHA PHX PHY and pulls, PHP/PLP, JSR/RTS within RAM =================================================
.macro PushVal i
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

SecStack:
  lda #8
  sta CNT
@It:
  ldx #0
@Fill:
  jsr RngCore
  lda RC
  sta StackBuf,x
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
.if INJECT = 9
  jsr Inj9
.endif
  ldx #0
@Check:
  lda StackGot,x
  AddSum 8
  lda StackGot,x
  cmp StackBuf,x
  beq @Ok
  sta RecV1
  sta RecV3
  lda StackBuf,x
  sta RecV2
  stx RecAddr
  lda #$01
  sta RecAddr+1
  stz RecBefore
  lda #$48
  sta RecOp
  lda #8
  jsr Record
@Ok:
  inx
  cpx #16
  bne @Check
  sec                                   ; PHP/PLP keeps the carry across a CLC
  php
  clc
  plp
  bcs @Flags
  lda #$01
  sta RecV1
  stz RecV2
  stz RecV3
  stz RecAddr
  lda #$01
  sta RecAddr+1
  stz RecBefore
  lda #$28
  sta RecOp
  lda #8
  jsr Record
@Flags:
  lda #0
  jsr StackSub                          ; returns $5A
  cmp #$5A
  beq @Sub
  sta RecV1
  sta RecV3
  lda #$5A
  sta RecV2
  stz RecAddr
  lda #$01
  sta RecAddr+1
  stz RecBefore
  lda #$20
  sta RecOp
  lda #8
  jsr Record
@Sub:
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 8, 144                     ; 8 x (16 values, PHP/PLP, JSR/RTS)
  rts

StackSub:
  lda #$5A
  rts

; ==== 10-14: a read-back section for each part fitted, on the device generators ===================================
SecVia:                                 ; 10: the VIA's T1 latches
  lda HwMask
  and #HW_VIA
  bne @Go
  rts
@Go:
  lda #16
  sta CNT
@It:
  ldx #DEV_VIA
  jsr RngDev
  lda DevSeeds+DEV_VIA
  sta Val
  lda CNT
  and #1
  tax
  lda Val
  sta VIA_T1LL,x
  lda VIA_T1LL,x
  sta V1
.if INJECT = 13
  jsr Inj13
.endif
  lda V1
  cmp Val
  beq @Sum
  lda VIA_T1LL,x
  sta RecV3
  txa
  clc
  adc #<VIA_T1LL
  sta RecAddr
  lda #>VIA_T1LL
  sta RecAddr+1
  stz RecBefore
  lda #10
  jsr RecordDev
@Sum:
  lda V1
  AddSum 10
  dec CNT
  bne @It
  AddChances 10, 16
  rts

SecRtc:                                 ; 11: a byte of the RTC's memory, then its old value put back
  lda HwMask
  and #HW_RTC
  bne @Go
  rts
@Go:
  lda #16
  sta CNT
@It:
  ldx #DEV_RTC
  jsr RngDev
  lda DevSeeds+DEV_RTC
  sta Addr
  lda DevSeeds+DEV_RTC+1
  sta Val
  lda Addr
  sta RTC_RAM_ADDR
  lda RTC_RAM_DATA
  sta Old
  lda Addr
  sta RTC_RAM_ADDR
  lda Val
  sta RTC_RAM_DATA
  lda Addr
  sta RTC_RAM_ADDR
  lda RTC_RAM_DATA
  sta V1
.if INJECT = 25
  jsr Inj25
.endif
  lda V1
  cmp Val
  beq @Put
  lda Addr                              ; a re-read
  sta RTC_RAM_ADDR
  lda RTC_RAM_DATA
  sta RecV3
  lda Addr
  sta RecAddr
  lda #>RTC_RAM_DATA
  sta RecAddr+1
  stz RecBefore
  lda #11
  jsr RecordDev
@Put:
  lda V1
  AddSum 11
  lda Addr
  sta RTC_RAM_ADDR
  lda Old
  sta RTC_RAM_DATA
  lda Addr
  sta RTC_RAM_ADDR
  lda RTC_RAM_DATA
  sta V1
  cmp Old
  beq @Sum                              ; (not summed: the old value is whatever the clock held)
  lda Addr                              ; a re-read
  sta RTC_RAM_ADDR
  lda RTC_RAM_DATA
  sta RecV3
  lda Old
  sta Val
  lda Addr
  sta RecAddr
  lda #>RTC_RAM_DATA
  sta RecAddr+1
  stz RecBefore
  lda #11
  jsr RecordDev
@Sum:
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 11, 32
  rts

SecCf:                                  ; 12: the CF card's task-file registers
  lda HwMask
  and #HW_CF
  bne @Go
  rts
@Go:
  jsr CfReady
  bcc @Ready
  inc CfNotReady
  bne @NR
  inc CfNotReady+1
@NR:
  lda #16                               ; move the generator on as if the section had run
  sta CNT
@Skip:
  ldx #DEV_CF
  jsr RngDev
  dec CNT
  bne @Skip
  rts
@Ready:
  lda #16
  sta CNT
@It:
  ldx #DEV_CF
  jsr RngDev
  lda DevSeeds+DEV_CF
  sta Val
  lda CNT
  and #3
  tax
  lda Val
  sta CF_SECT_CNT,x
  lda CF_SECT_CNT,x
  sta V1
.if INJECT = 26
  jsr Inj26
.endif
  lda V1
  cmp Val
  beq @Sum
  lda CF_SECT_CNT,x
  sta RecV3
  txa
  clc
  adc #<CF_SECT_CNT
  sta RecAddr
  lda #>CF_SECT_CNT
  sta RecAddr+1
  stz RecBefore
  lda #12
  jsr RecordDev
@Sum:
  lda V1
  AddSum 12
  dec CNT
  bne @It
  AddChances 12, 16
  rts

CfReady:                                ; C = 1 if BSY never cleared in 65,536 polls
  ldx #0
  ldy #0
@W:
  lda CF_STATUS
  bpl @Ok
  dex
  bne @W
  dey
  bne @W
  sec
  rts
@Ok:
  clc
  rts

SecVdp:                                 ; 13: VRAM $2000-$2FFF through port B, as the write check did
  lda HwMask
  and #HW_VID
  bne @Go
  rts
@Go:
  lda VC_DATA2                          ; any data access resets port B's command flip-flop
  lda #16
  sta CNT
@It:
  ldx #DEV_VDP
  jsr RngDev
  lda DevSeeds+DEV_VDP
  sta Addr
  lda DevSeeds+DEV_VDP+1
  and #$0F
  ora #$20
  sta Addr+1
  ldx #DEV_VDP
  jsr RngDev
  lda DevSeeds+DEV_VDP
  sta Val
  lda Addr
  sta VC_REG2
  lda Addr+1
  ora #$40                              ; set for write
  sta VC_REG2
  lda Val
  sta VC_DATA2
  lda Addr
  sta VC_REG2
  lda Addr+1                            ; set for read
  sta VC_REG2
  lda VC_DATA2
  sta V1
.if INJECT = 27
  jsr Inj27
.endif
  lda V1
  cmp Val
  beq @Sum
  lda Addr                              ; a re-read
  sta VC_REG2
  lda Addr+1
  sta VC_REG2
  lda VC_DATA2
  sta RecV3
  lda Addr
  sta RecAddr
  lda Addr+1
  sta RecAddr+1
  stz RecBefore
  lda #13
  jsr RecordDev
@Sum:
  lda V1
  AddSum 13
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 13, 16
  rts

SecBank:                                ; 14: window 0 of the banked RAM, banks $F0-$FF
  lda HwMask
  and #HW_RAM_L
  bne @Go
  rts
@Go:
  lda #16
  sta CNT
@It:
  ldx #DEV_BANK
  jsr RngDev
  lda DevSeeds+DEV_BANK
  and #$0F
  ora #$F0
  sta Bank
  sta BANK0_LATCH
  lda DevSeeds+DEV_BANK+1
  sta Addr
  ldx #DEV_BANK
  jsr RngDev
  lda DevSeeds+DEV_BANK
  and #$03
  ora #((>BANK0_LATCH) & $FC)           ; $80-$83
  sta Addr+1
  cmp #>BANK0_LATCH                     ; never the latch byte itself
  bne @A
  lda Addr
  cmp #<BANK0_LATCH
  bne @A
  dec Addr
@A:
  lda DevSeeds+DEV_BANK+1
  sta Val
  lda Addr
  sta PTR
  lda Addr+1
  sta PTR+1
  lda Val
  sta (PTR)
  lda (PTR)
  sta V1
.if INJECT = 14
  jsr Inj14
.endif
  lda V1
  cmp Val
  beq @Sum
  lda (PTR)
  sta RecV3
  lda Addr
  sta RecAddr
  lda Addr+1
  sta RecAddr+1
  lda Bank
  sta RecBefore
  lda #14
  jsr RecordDev
@Sum:
  lda V1
  AddSum 14
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 14, 16
  rts

DeviceInit:
  lda HwMask
  and #HW_VIA
  beq @NoVia
  lda VIA_T1LL
  sta ViaSave
  lda VIA_T1LH
  sta ViaSave+1
@NoVia:
  lda HwMask
  and #HW_RTC
  beq @NoRtc
  lda RTC_CTRL_B
  sta CtrlB
  and #<~RTC_BME
  sta RTC_CTRL_B
@NoRtc:
  rts

DeviceFinish:
  lda HwMask
  and #HW_VIA
  beq @NoVia
  lda ViaSave
  sta VIA_T1LL
  lda ViaSave+1
  sta VIA_T1LH
@NoVia:
  lda HwMask
  and #HW_RTC
  beq @NoRtc
  lda CtrlB
  sta RTC_CTRL_B
@NoRtc:
  lda HwMask
  and #HW_RAM_L
  beq @NoBank
  stz BANK0_LATCH
@NoBank:
  rts

; ==== 9 FLOW-ROM: RTS, RTI, JMP (ind), JSR and JMP (a,X) into an RTS byte in ROM, the registers checked after ======
.macro FlowRegs                         ; the known registers and flags, set last before each transfer
  lda FlC
  lsr a                                 ; C
  clv
  lda FlA
  ldx FlX
  ldy FlY                               ; N and Z: from Y
.endmacro

SecFlow:
  lda #64
  sta CNT
@It:
  jsr RngCore
  ldy RC
  lda (PADL),y
  sta Lo
  lda (PADH),y
  sta Hi
.if INJECT = 10 .or INJECT = 11 .or INJECT = 20 .or INJECT = 99
  jsr InjFlow
.endif
  sec
  lda Lo
  sbc #1
  sta PadM1
  lda Hi
  sbc #0
  sta PadM1+1
@Shape:
  jsr RngCore
  lda RC+1
  and #7
  cmp #5
  bcs @Shape
  sta Shape
  lda RC+1
  lsr a
  lsr a
  lsr a
  and #$01
  sta FlC
  lda RC
  sta FlA
  jsr RngCore
  lda RC
  sta FlX
  lda RC+1
  sta FlY
  and #$80                              ; ExpP, what PHP will push on the way back: N and Z from Y, C from FlC,
  ora #$34                              ; V and D clear, I set, and B and bit 5, which PHP always sets
  ora FlC
  ldx FlY
  bne @NZ
  ora #$02
@NZ:
  sta ExpP
.if INJECT = 98
  jsr InjTrace
.endif
  tsx
  stx ExpS
  lda Shape
  asl a
  tax
  jmp (@Tab,x)
@Tab:     .word @Rts, @Rti, @Jmp, @Jsr, @Jmx
@Rts:                                   ; 0: RTS pulls the pad - 1, and lands on the pad
  lda #>(@Back-1)
  pha
  lda #<(@Back-1)
  pha
  lda PadM1+1
  pha
  lda PadM1
  pha
  FlowRegs
  rts
@Rti:                                   ; 1: RTI pulls P and the pad itself
  lda #>(@Back-1)
  pha
  lda #<(@Back-1)
  pha
  lda Hi
  pha
  lda Lo
  pha
  lda ExpP
  pha
  FlowRegs
  rti
@Jmp:                                   ; 2: JMP (ind)
  lda #>(@Back-1)
  pha
  lda #<(@Back-1)
  pha
  lda Lo
  sta VEC
  lda Hi
  sta VEC+1
  FlowRegs
  jmp (VEC)
@Jmx:                                   ; 4: JMP (a,X), X seeded
  ldx FlX
  lda Lo
  sta JXTAB,x
  lda Hi
  sta JXTAB+1,x
  lda #>(@Back-1)
  pha
  lda #<(@Back-1)
  pha
  FlowRegs
  jmp (JXTAB,x)
@Jsr:                                   ; 3: JSR from the patch area: the pad's RTS goes back there, and its RTS here
  lda Lo
  sta J_OP+1
  lda Hi
  sta J_OP+2
  FlowRegs
  jsr JsrOp
@Back:                                  ; every shape comes back here, through the pad's RTS
  php
  sei
  cld
  sta GotA
  stx GotX
  sty GotY
  pla
  sta GotP
  tsx
  stx GotS
  ldx ExpS
  txs                                   ; the stack as it was, whatever happened
  stz TMP                               ; which registers came back wrong: A 01, X 02, Y 04, P 08, S 10
  lda GotA
  cmp FlA
  beq @X
  lda #$01
  tsb TMP
@X:
  lda GotX
  cmp FlX
  beq @Y
  lda #$02
  tsb TMP
@Y:
  lda GotY
  cmp FlY
  beq @P
  lda #$04
  tsb TMP
@P:
  lda GotP
  cmp ExpP
  beq @S
  lda #$08
  tsb TMP
@S:
  lda GotS
  cmp ExpS
  beq @Chk
  lda #$10
  tsb TMP
@Chk:
  lda TMP
  beq @Ok
  sta RecV1
  lda GotS
  sta RecV2
  lda GotP
  sta RecV3
  lda Lo
  sta RecAddr
  lda Hi
  sta RecAddr+1
  lda Shape
  sta RecBefore
  tax
  lda FlowOps,x
  sta RecOp
  lda #9
  jsr Record
@Ok:
  dec CNT
  beq @Done
  jmp @It
@Done:
  AddChances 9, 64
  rts

FlowOps:  .byte $60, $40, $6C, $20, $7C ; RTS, RTI, JMP (ind), JSR, JMP (a,X)

ChoosePads:                             ; PadSel and the pad pointers: every pad only if both sums of $C000-$FFFF
  lda RomSums+2                         ; are the BIOS's, the Kernal's otherwise (always safe)
  cmp #<BIOS_UPPER_SUM
  bne @Ker
  lda RomSums+3
  cmp #>BIOS_UPPER_SUM
  bne @Ker
  lda RomSums+6
  cmp #<BIOS_UPPER_SUM
  bne @Ker
  lda RomSums+7
  cmp #>BIOS_UPPER_SUM
  bne @Ker
  lda #'A'
  sta PadSel
  lda #<PadsAllLo
  sta PADL
  lda #>PadsAllLo
  sta PADL+1
  lda #<PadsAllHi
  sta PADH
  lda #>PadsAllHi
  sta PADH+1
  rts
@Ker:
  lda #'K'
  sta PadSel
  lda #<PadsKerLo
  sta PADL
  lda #>PadsKerLo
  sta PADL+1
  lda #<PadsKerHi
  sta PADH
  lda #>PadsKerHi
  sta PADH+1
  rts

; ==== BRK and NMI, caught for the run ==============================================================================
OnBrk:                                  ; from the Kernal's IRQ handler, with P, PCL and PCH on the stack
  sei
  cld
  tsx
  sec
  lda $0102,x                           ; BRK pushed its address + 2
  sbc #2
  sta Addr
  lda $0103,x
  sbc #0
  sta Addr+1
  jsr NewLine
  lda #'X'
  jsr TxByte
  jsr Space
  lda CurSec
  jsr Hex8
  jsr Space
  lda Pass+1
  jsr Hex8
  lda Pass
  jsr Hex8
  jsr Space
  lda Addr+1
  jsr Hex8
  lda Addr
  jsr Hex8
  jsr CrLf
@Halt:
  .byte $DB                             ; STP: the owner resets the ACE
  bra @Halt

OnNmi:
  inc NmiCount
  bne @R
  inc NmiCount+1
@R:
  rti

; ==== Shared =======================================================================================================
; Record a mismatch: A = section. RecAddr, RecBefore and RecOp are set, and V1, V2, V3 (RecordV) or V1, Val, RecV3
; (RecordDev) or RecV1-3 (Record) hold the values. Keeps X and Y. The record, by section:
;   1      address, the lda's value, 00, a re-read, 00, B1
;   2-5    address, first read, second read, a third read, the pointer's or operand's low byte, the opcode
;   6      address, the result, the expected result, a re-read, the value before, the opcode
;   7      address, the value read back, the value stored, a re-read, the index, the opcode
;   8      $01nn (n = the value's slot), the value pulled, the value pushed, the same, 00, 48 / 28 / 20
;   9      the pad, the registers wrong (A 01 X 02 Y 04 P 08 S 10), S and P as they came back, the shape, the opcode
;   10-14  address, the value read, the value written, a re-read, 00 (14: the bank), AD
RecordV:
  pha
  lda V1
  sta RecV1
  lda V2
  sta RecV2
  lda V3
  sta RecV3
  pla
  jmp Record

RecordDev:
  pha
  lda V1
  sta RecV1
  lda Val
  sta RecV2
  lda #$AD
  sta RecOp
  pla
Record:
  phx
  phy
  sta RecSec
  asl
  asl
  tax
  inc Fails,x
  bne @F
  inc Fails+1,x
  bne @F
  inc Fails+2,x
  bne @F
  inc Fails+3,x
@F:
  inc Total
  bne @T
  inc Total+1
  bne @T
  inc Total+2
  bne @T
  inc Total+3
@T:
  lda RecN+1
  cmp #>MAXREC
  bcc @Keep
  bne @Done
  lda RecN
  cmp #<MAXREC
  bcs @Done
@Keep:
  lda RecN                              ; PTR2 = RECBUF + RecN * 10
  asl
  sta RecT
  lda RecN+1
  rol
  sta RecT+1                            ; RecN * 2
  lda RecT
  asl
  sta PTR2
  lda RecT+1
  rol
  sta PTR2+1
  asl PTR2
  rol PTR2+1                            ; RecN * 8
  clc
  lda PTR2
  adc RecT
  sta PTR2
  lda PTR2+1
  adc RecT+1
  clc
  adc #>RECBUF
  sta PTR2+1
  ldy #0
  lda RecSec
  sta (PTR2),y
  iny
  lda Pass
  sta (PTR2),y
  iny
  lda Pass+1
  sta (PTR2),y
  iny
  lda RecAddr
  sta (PTR2),y
  iny
  lda RecAddr+1
  sta (PTR2),y
  iny
  lda RecV1
  sta (PTR2),y
  iny
  lda RecV2
  sta (PTR2),y
  iny
  lda RecV3
  sta (PTR2),y
  iny
  lda RecBefore
  sta (PTR2),y
  iny
  lda RecOp
  sta (PTR2),y
  inc RecN
  bne @Done
  inc RecN+1
@Done:
  ply
  plx
  rts

RngCore:                                ; 16-bit xorshift (7, 9, 8): RC
  lda RC+1
  lsr
  lda RC
  ror
  eor RC+1
  sta RC+1
  ror
  eor RC
  sta RC
  eor RC+1
  sta RC+1
  rts

RngDev:                                 ; the same, on the device generator at DevSeeds+X
  lda DevSeeds+1,x
  lsr
  lda DevSeeds,x
  ror
  eor DevSeeds+1,x
  sta DevSeeds+1,x
  ror
  eor DevSeeds,x
  sta DevSeeds,x
  eor DevSeeds+1,x
  sta DevSeeds+1,x
  rts

PickZ:                                  ; A -> a zero-page address in $02-$EE (so A+1 <= $EF)
  cmp #$EF
  bcc @Low
  sbc #$80                              ; $EF-$FF -> $6F-$7F (C is set)
@Low:
  cmp #2
  bcs @Ok
  adc #2                                ; C is clear
@Ok:
  rts

PickRomPage:                            ; A = a ROM page, $A0-$FF, each equally likely
@Draw:
  jsr RngCore
  lda RC
  and #$7F
  cmp #96
  bcs @Draw
  adc #$A0                              ; C is clear
  rts

FillPattern:                            ; $4000-$7FFF: the pattern
  stz PTR
  lda #PATT_FIRST
  sta PTR+1
@Page:
  ldy #0
@Byte:
  ldx PTR+1
  tya
  jsr PattAt
  sta (PTR),y
  iny
  bne @Byte
  inc PTR+1
  lda PTR+1
  cmp #PATT_END
  bne @Page
  rts

PattAt:                                 ; A = the pattern's byte at offset A of page X: Sbox[A ^ Sbox[X]] ^ K
  eor Sbox,x
  tax
  lda Sbox,x
  eor K
  rts

Restore:                                ; an RMW or WRITE target back to the pattern (zero page stays as it is)
  lda Addr+1
  beq @Zp
  tax
  lda Addr
  jsr PattAt
  sta (PTR)
@Zp:
  rts

CodeSum:                                ; A/X = the 16-bit sum of the whole program, $0800 to its last byte
  lda #<ProgStart
  sta PTR
  lda #>ProgStart
  sta PTR+1
  stz TMP
  stz ZI
@L:
  lda (PTR)
  clc
  adc TMP
  sta TMP
  bcc @N
  inc ZI
@N:
  inc PTR
  bne @C
  inc PTR+1
@C:
  lda PTR
  cmp #<PatchEnd
  bne @L
  lda PTR+1
  cmp #>PatchEnd
  bne @L
  lda TMP
  ldx ZI
  rts

RomSum:                                 ; X = 0 or 4: RomSums+X = the sum of $A000-$BFFF, RomSums+X+2 of $C000-$FFFF
  stz PTR
  lda #$A0
  sta PTR+1
  ldy #0
@Byte:
  lda (PTR),y
  clc
  adc RomSums,x
  sta RomSums,x
  bcc @NoC
  inc RomSums+1,x
@NoC:
  iny
  bne @Byte
  inc PTR+1
  beq @Done
  lda PTR+1
  cmp #$C0
  bne @Byte
  inx                                   ; $C000 on: the second sum
  inx
  bra @Byte
@Done:
  rts

; ---- Output, straight to the ACIA -----------------------------------------------------------------------------------
TxByte:                                 ; A out, added to the line's checksum. Keeps X and Y.
  pha
  clc
  adc LineSum
  sta LineSum
  pla
.if INJECT = 15 .or INJECT = 16
  jsr InjTx
  bcc TxRaw
  rts
.endif
TxRaw:                                  ; A out, not summed. Keeps X and Y.
  pha
  phx
  ldx #0
@Wait:                                  ; 2,300 cycles that touch only RAM: the last byte has gone by the time it
  nop                                   ; polls, so the poll (whose operand's high byte comes from RAM, the fault's
  nop                                   ; shape) is read about once a byte, not a hundred times
  dex
  bne @Wait
  plx
@Poll:
  lda SC_STATUS
  and #SC_TDRE
  beq @Poll
  pla
  sta SC_DATA
  rts

NewLine:                                ; CR LF, not summed; a new line's checksum starts
  lda #$0D
  jsr TxRaw
  lda #$0A
  jsr TxRaw
  stz LineSum
  rts

CrLf:                                   ; end a line: '~' and its checksum, then CR LF
  lda LineSum
  sta LineOut
  lda #'~'
  jsr TxByte
  lda LineOut
  jsr Hex8
  jmp NewLine

Space:
  lda #' '
  jmp TxByte

Hex8:
  pha
  lsr
  lsr
  lsr
  lsr
  jsr @Nib
  pla
  and #$0F
@Nib:
  cmp #10
  bcc @Dig
  adc #6
@Dig:
  adc #'0'
  jmp TxByte

Hex32:                                  ; the 4 bytes at (PTR), most significant first
  ldy #3
@B:
  lda (PTR),y
  jsr Hex8
  dey
  bpl @B
  rts

PrintStr:                               ; X = offset in Strings
  lda Strings,x
  beq @Done
  jsr TxByte
  inx
  bra PrintStr
@Done:
  rts

Header:
  jsr NewLine
  ldx #<(SBanner - Strings)
  jsr PrintStr
  jsr CrLf
  lda #'S'
  jsr TxByte
  jsr Space
  lda #>SEED
  jsr Hex8
  lda #<SEED
  jsr Hex8
  jsr Space
  lda #'H'
  jsr TxByte
  jsr Space
  lda HwMask
  jsr Hex8
  jsr Space
  lda #'Q'
  jsr TxByte
  jsr Space
  lda #>PASSES
  jsr Hex8
  lda #<PASSES
  jsr Hex8
  jsr CrLf
  ldx #<(SK0 - Strings)
  jsr PrintStr
  lda StartSum+1
  jsr Hex8
  lda StartSum
  jsr Hex8
  jsr CrLf
  lda #'M'
  jsr TxByte
  ldx #0
@M:
  jsr Space
  lda RomSums+1,x
  jsr Hex8
  lda RomSums,x
  jsr Hex8
  inx
  inx
  cpx #8
  bne @M
  jsr Space
  lda PadSel
  jsr TxByte
  jmp CrLf

Progress:
  lda #'P'
  jsr TxByte
  jsr Space
  lda Pass+1
  jsr Hex8
  lda Pass
  jsr Hex8
  jsr Space
  lda #<Total
  sta PTR
  lda #>Total
  sta PTR+1
  jsr Hex32
  jmp CrLf

Report:
.if INJECT = 15 .or INJECT = 16
  lda #1
  sta InjOn
.endif
  jsr NewLine                           ; the end of the marker run
  lda #1
  sta CNT
@Sec:
  lda #'C'
  jsr TxByte
  jsr Space
  lda CNT
  jsr Hex8
  jsr Space
  lda CNT
  asl
  asl
  clc
  adc #<Chances
  sta PTR
  lda #>Chances
  adc #0
  sta PTR+1
  jsr Hex32
  jsr Space
  lda CNT
  asl
  asl
  clc
  adc #<Fails
  sta PTR
  lda #>Fails
  adc #0
  sta PTR+1
  jsr Hex32
  jsr Space
  ldx CNT
  lda SumB,x
  jsr Hex8
  ldx CNT
  lda SumA,x
  jsr Hex8
  jsr CrLf
  inc CNT
  lda CNT
  cmp #15
  bne @Sec
  lda #'F'
  jsr TxByte
  jsr Space
  lda CfNotReady+1
  jsr Hex8
  lda CfNotReady
  jsr Hex8
  jsr CrLf
  lda #'N'
  jsr TxByte
  jsr Space
  lda NmiCount+1
  jsr Hex8
  lda NmiCount
  jsr Hex8
  jsr CrLf
  stz PTR2                              ; the records
  lda #>RECBUF
  sta PTR2+1
  lda RecN
  sta Addr
  lda RecN+1
  sta Addr+1
@Rec:
  lda Addr
  ora Addr+1
  beq @RecDone
  lda #'R'
  jsr TxByte
  ldy #0
  jsr @Field                            ; section
  ldy #2
  jsr @Field2                           ; pass
  ldy #4
  jsr @Field2                           ; address
  ldy #5
@More:
  jsr @Field                            ; v1, v2, v3, before, op
  iny
  cpy #RECSIZE
  bne @More
  jsr CrLf
  clc
  lda PTR2
  adc #RECSIZE
  sta PTR2
  bcc @NoC
  inc PTR2+1
@NoC:
  lda Addr
  bne @Dec
  dec Addr+1
@Dec:
  dec Addr
  bra @Rec
@RecDone:
  ldx #<(SK1 - Strings)
  jsr PrintStr
  lda EndSum+1
  jsr Hex8
  lda EndSum
  jsr Hex8
  jsr CrLf
  lda #'T'
  jsr TxByte
  jsr Space
  lda #<Total
  sta PTR
  lda #>Total
  sta PTR+1
  jsr Hex32
  jsr CrLf
  lda #DONE_MARK
  jsr TxByte
  jmp CrLf
@Field:                                 ; " " and the byte at (PTR2),Y
  jsr Space
  lda (PTR2),y
  jmp Hex8
@Field2:                                ; " " and the 16-bit value at (PTR2),Y-1, high byte first
  jsr Space
  lda (PTR2),y
  jsr Hex8
  dey
  lda (PTR2),y
  jmp Hex8

Strings:
SBanner:  .byte "CHECKER BU2", $00
SK0:      .byte "K0 ", $00
SK1:      .byte "K1 ", $00

; ---- Fault injection: proof builds only ----------------------------------------------------------------------------
.macro InjAt p                          ; Z = 1 in pass p (0-255)
  lda Pass+1
  bne :+
  lda Pass
  cmp #p
:
.endmacro

.if INJECT = 1                          ; 2 PTR-ROM, pass 3, one read: D5 of the first read flipped
Inj1:
  InjAt 3
  bne @R
  lda CNT
  cmp #$80
  bne @R
  lda V1
  eor #$20
  sta V1
@R:
  rts
.endif
.if INJECT = 2                          ; 3 PTR-RAM, pass 5: D4 stuck high on every first read
Inj2:
  InjAt 5
  bne @R
  lda V1
  ora #$10
  sta V1
@R:
  rts
.endif
.if INJECT = 3                          ; 4 OPND-ROM, pass 7: A13 wrong on the first read of the first ROM page
Inj3:                                   ; from $C000 up (so the wrong address is ROM too, and its value known)
  InjAt 7
  bne @R
  lda InjDone
  bne @R
  lda Hi
  cmp #$C0
  bcc @R
  inc InjDone
  lda O_M1+2
  eor #$20
  sta O_M1+2
@R:
  rts
.endif
.if INJECT = 4                          ; 7 WRITE, pass 9, one store skipped: C = 1 to skip
Inj4:
  InjAt 9
  bne @No
  lda CNT
  cmp #$20
  bne @No
  sec
  rts
@No:
  clc
  rts
.endif
.if INJECT = 5                          ; 1 ROMREADS, pass 2, page $DF, Y = $10: D5 of the lda's value flipped
Inj5:
  php
  pha
  InjAt 2
  bne @R
  lda CurPage
  cmp #$DF
  bne @R
  cpy #$10
  bne @R
  pla
  eor #$20
  plp
  rts
@R:
  pla
  plp
  rts
.endif
.if INJECT = 6                          ; 2 PTR-ROM, pass 4, one read pair: D5 of both reads flipped alike
Inj6:
  InjAt 4
  bne @R
  lda CNT
  cmp #$60
  bne @R
  lda V1
  eor #$20
  sta V1
  sta V2
@R:
  rts
.endif
.if INJECT = 7                          ; 5 OPND-RAM, pass 6, one read: D2 of the first read flipped
Inj7:
  InjAt 6
  bne @R
  lda CNT
  cmp #$30
  bne @R
  lda V1
  eor #$04
  sta V1
@R:
  rts
.endif
.if INJECT = 8                          ; 6 RMW, pass 8: the first operation that changes the value is skipped
Inj8:
  InjAt 8
  bne @No
  lda InjDone
  bne @No
  lda Expect
  cmp Val
  beq @No
  inc InjDone
  sec
  rts
@No:
  clc
  rts
.endif
.if INJECT = 9                          ; 8 STACK, pass 10, the first round: bit 0 of one pulled value flipped
Inj9:
  InjAt 10
  bne @R
  lda CNT
  cmp #8
  bne @R
  lda StackGot+5
  eor #$01
  sta StackGot+5
@R:
  rts
.endif
.if INJECT = 10 .or INJECT = 11 .or INJECT = 20 .or INJECT = 99
.if INJECT = 10
Inj_Pass = 11
Inj_Cnt = 64
.elseif INJECT = 99
Inj_Pass = INJ_PASS
Inj_Cnt = INJ_CNT
.else
Inj_Pass = 12
Inj_Cnt = 64
.endif
InjFlow:                               ; 9 FLOW-ROM: 10 a pad that changes X and comes back, 11 one that BRKs,
  InjAt Inj_Pass                        ; 20 one that stops the CPU, 99 (the sweep) the pad's high byte ORed
  bne @R
  lda CNT
  cmp #Inj_Cnt
  bne @R
.if INJECT = 10
  lda #<INJ_REG_PAD
  sta Lo
  lda #>INJ_REG_PAD
  sta Hi
.elseif INJECT = 11
  lda #<INJ_BRK_PAD
  sta Lo
  lda #>INJ_BRK_PAD
  sta Hi
.elseif INJECT = 20
  .byte $DB                            ; STP
.else
  lda Hi
  ora #INJ_OR
  sta Hi
.endif
@R:
  rts
.endif
.if INJECT = 22                         ; 3 PTR-RAM, pass 16, one first read: the pointer's high byte read with D5 0
Inj22:                                  ; read as 1, so the read lands $2000 up, in the pattern RMW and WRITE keep
  InjAt 15
  bne @R
  lda CNT
  cmp #$40
  bne @R
  lda Off
  sta PTR
  lda Hi
  ora #$20
  sta PTR+1
  lda (PTR)
  sta V1
@R:
  rts
.endif
.if INJECT = 23                         ; 5 OPND-RAM, pass 16, the first operand on pages $40-$4F: its high byte read
Inj23:                                  ; with D4 0 read as 1 on the first read, so it lands $1000 up
  InjAt 15
  bne @R
  lda InjDone
  bne @R
  lda Hi
  and #$10
  bne @R
  inc InjDone
  jsr OpndOff
  sta PTR
  lda Hi
  ora #$10
  sta PTR+1
  lda (PTR)
  sta V1
@R:
  rts
.endif
.if INJECT = 24                         ; 6 RMW, pass 6: a jump into BASIC ($C000), outside FLOW-ROM. Whatever BASIC
Inj24:                                  ; prints must reach serial, with video or without
  InjAt 5
  bne @R
  jmp $C000
@R:
  rts
.endif
.if INJECT = 25 .or INJECT = 26 .or INJECT = 27 ; 11 RTC, 12 CF, 13 VDP, pass 3, the first read: bit 0 flipped
Inj25:
Inj26:
Inj27:
  InjAt 3
  bne @R
  lda CNT
  cmp #16
  bne @R
  lda V1
  eor #$01
  sta V1
@R:
  rts
.endif
.if INJECT = 28                         ; after the end mark: IO_MODE as restored, as "I hh", for the proof to
Inj28:                                  ; compare with what the BIOS set at boot
  lda #'I'
  jsr TxByte
  jsr Space
  lda IO_MODE
  jsr Hex8
  jmp CrLf
.endif
.if INJECT = 98                         ; the sweep's trace: each FLOW-ROM iteration of pass INJ_PASS, as [cc hh ll s]
InjTrace:                               ; (raw, outside the line checksums: a trace build's output isn't checked)
  InjAt INJ_PASS
  bne @R
  lda #'['
  jsr TxRaw
  lda CNT
  jsr @Hex
  lda Hi
  jsr @Hex
  lda Lo
  jsr @Hex
  lda Shape
  jsr @Hex
  lda #']'
  jmp TxRaw
@R:
  rts
@Hex:
  pha
  lsr
  lsr
  lsr
  lsr
  jsr @Nib
  pla
  and #$0F
@Nib:
  cmp #10
  bcc @Dig
  adc #6
@Dig:
  adc #'0'
  jmp TxRaw
.endif
.if INJECT = 12                         ; 3 PTR-RAM, pass 13: a BRK outside FLOW-ROM
Inj12:
  InjAt 13
  bne @R
  brk
  .byte $00
@R:
  rts
.endif
.if INJECT = 13                         ; 10 VIA, pass 3, one read: bit 0 flipped
Inj13:
  pha
  InjAt 3
  bne @R
  lda CNT
  cmp #16
  bne @R
  lda V1
  eor #$01
  sta V1
@R:
  pla
  rts
.endif
.if INJECT = 14                         ; 14 BANK, pass 3, one read: bit 0 flipped
Inj14:
  pha
  InjAt 3
  bne @R
  lda CNT
  cmp #16
  bne @R
  lda V1
  eor #$01
  sta V1
@R:
  pla
  rts
.endif
.if INJECT = 15 .or INJECT = 16         ; the report's 10th character: 15 changed on the wire, 16 never sent
InjTx:                                  ; A = the byte; C = 1 to drop it
  pha
  lda InjOn
  beq @Pass
  lda InjDone
  bne @Pass
  inc InjCount
  lda InjCount
  cmp #10
  bne @Pass
  inc InjDone
  pla
.if INJECT = 15
  eor #$01
  clc
.else
  sec
.endif
  rts
@Pass:
  pla
  clc
  rts
.endif
.if INJECT = 19                         ; 4 OPND-ROM, pass 14: one chance too many
Inj19:
  InjAt 14
  bne @R
  inc Chances+4*4
@R:
  rts
.endif
.if INJECT = 21                         ; 5 OPND-RAM, pass 13: the CPU stops outside FLOW-ROM
Inj21:
  InjAt 13
  bne @R
  .byte $DB                            ; STP
@R:
  rts
.endif

; ---- The landing pads (pads.py), inside the checksum; then everything the checker patches, also inside it --------
.include "pads.inc"

PatchStart:
PtrPair:
P_L1:
  lda ($00),y
  sta V1
P_L2:
  lda ($00),y
  sta V2
  rts
PtrOne:
P_L3:
  lda ($00),y
  sta V3
  rts
OpndPair:
O_M1:
  lda $FFFF
  sta V1
O_M2:
  lda $FFFF
  sta V2
  rts
OpndOne:
O_M3:
  lda $FFFF
  sta V3
  rts
RmwOp:
R_OP:
  inc $FFFF
  rts
WrOp:
W_OP:
  sta $FFFF
  rts
JsrOp:
J_OP:
  jsr $FFFF
  rts
PatchEnd:
.assert PatchEnd < RECBUF, error, "the program runs into RECBUF"
