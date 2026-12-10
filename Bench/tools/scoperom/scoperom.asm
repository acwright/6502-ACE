; Bench/tools/scoperom/scoperom.asm: SCOPEROM build B (SCOPEROM.md). Author: A.C. Wright.
;
; A ROM for U8 that needs no BIOS, no serial port and no host. At reset it sets up the VIA, copies the read loop to
; $0200 and runs it there for ever. The loop reads every byte of the page-filled ROM pages $C0-$FE through the pointer
; at $3B/$3C (romreads's and BU2 ROMREADS's own), so the cycle before each ROM read is the pointer's page byte, read
; from RAM. Every byte of page $PP holds $PP, so a page byte read wrong returns another page's number, and its XOR with
; the right page names the bits that read wrong.
;
; The signals (SCOPEROM.md, *The signals*):
;   PA0 (J10 pin 4)  the scope pin. Every event pulls it low, 12 cycles after the page byte's read; the length of the
;                    low pulse says which event: a good reference read (once a pass, the heartbeat), a miss on other
;                    bits, a miss on the probed bit, an NMI. A crash holds it low and stops the CPU.
;   PB0-PB7 (J9)     the record: each pin stays low once its bit has read wrong since power-on. Kept in the VIA's own
;                    output register, not in RAM.
;
; Interrupts stay off. The loop writes RAM only at $3C; the copy at reset writes $0200 on, and $3B once.
; The ATmega's encoders stay off: the ROM never writes the VIA's PCR, so CA2 and CB2 stay inputs.

.setcpu "65C02"
.import __LOOP_LOAD__, __LOOP_RUN__, __LOOP_SIZE__

; ---- The machine: AC6502-BIOS BIOS.inc (IO 6, the VIA, $9400-$940F) -------------------------------------------------
VIA_ORB         := $9400                ; port B, J9: the record
VIA_ORA         := $9401                ; port A, J10: PA0 is the scope pin
VIA_DDRB        := $9402
VIA_DDRA        := $9403

; ---- The loop ------------------------------------------------------------------------------------------------------
PTR             = $3B                   ; the pointer: low byte $3B, always $00; high byte $3C, the page byte
FIRST_PAGE      = $C0                   ; also the reference page: its D3, D4 and D5 are 0
LAST_PAGE       = $FE                   ; $FF holds the vectors
PROBE           = $20                   ; the probed bit, D5: its misses get the long pulse

; Pulse lengths, as counts of a 5-cycle wait (prove.mjs measures the pulses in cycles; SCOPEROM.md quotes them)
WAIT_OTHER      = 4                     ; a miss on other bits only: about 25 us at 2 MHz
WAIT_PROBE      = 14                    ; a miss on the probed bit: about 50 us
WAIT_NMI        = 40                    ; an NMI: about 105 us

; ==== Reset: in ROM ====================================================================================================
.segment "RESET"

Reset:
  sei
  cld
  ldx #$FF
  txs
  lda #$FF                              ; value before direction, so no line glitches low
  sta VIA_ORB
  sta VIA_ORA
  sta VIA_DDRB                          ; port B: all outputs, all high
  lda #$01
  sta VIA_DDRA                          ; port A: PA0 only; PA1-PA7 stay inputs
  stz PTR                               ; the pointer's low byte, $00, for good
  ldx #0
@Copy:
  lda __LOOP_LOAD__,x
  sta __LOOP_RUN__,x
  inx
  cpx #<__LOOP_SIZE__
  bne @Copy
  jmp Pass

; NMI: nothing on this machine should cause one. PA0 low for the NMI's own length, then back.
OnNmi:
  pha
NmiFall:
  stz VIA_ORA
  lda #WAIT_NMI
@Wait:
  dec a
  bne @Wait
  lda #$FF
NmiStore:
  sta VIA_ORA
  pla
  rti

; BRK or IRQ: interrupts are off for good, so either is a crash. PA0 held low, and the CPU stops.
OnIrq:
  stz VIA_ORA
  .byte $DB                             ; STP (W65C02S); ca65's 65C02 has no mnemonic for it

; ==== The loop: copied to $0200 and run there =========================================================================
; Cycle counts (W65C02S, no page crossed: the loop fits in $0200-$02FF and Ident is page-aligned):
;   lda (PTR),y  5   1 opcode, 2 operand, 3 RAM $3B, 4 RAM $3C (the read under test), 5 ROM $PPyy
;   cmp Ident,x  4   ROM $BF00+x = x
;   bne Strobe   2 / 3 taken       (the reference read takes bra Strobe, 3)
;   stz VIA_ORA  4   PA0's write on its 4th cycle: 12 cycles after the page byte's read
.segment "LOOP"

Pass:
  ldx #FIRST_PAGE
  stx PTR+1                             ; the page byte, written to RAM
  ldy #0
RefRead:
  lda (PTR),y                           ; the reference read: page $C0, Y = 0
  cmp Ident,x
  bra Strobe                            ; 3 cycles, as a taken bne

Page:
  stx PTR+1
  ldy #0
Read:
  lda (PTR),y
  cmp Ident,x
  bne Strobe
Next:
  iny
  bne Read
  inx
  cpx #LAST_PAGE + 1
  bne Page
  bra Pass

Strobe:
  stz VIA_ORA                           ; PA0 falls
  eor Ident,x                           ; A = the bits that read wrong: 0 on a good reference read
  bne Miss
  bra Rise                              ; a good reference read: the short pulse
Miss:
  bit #PROBE                            ; A unchanged; Z clear if the probed bit read wrong
  bne ProbeMiss
  eor #$FF                              ; 0 at each bit that read wrong
  and VIA_ORB                           ; port B's output register: the record so far
StoreOther:
  sta VIA_ORB                           ; each bit that read wrong now holds its J9 pin low
  lda #WAIT_OTHER
  bra MissWait
ProbeMiss:
  eor #$FF
  and VIA_ORB
StoreProbe:
  sta VIA_ORB
  lda #WAIT_PROBE
MissWait:
  dec a
  bne MissWait
Rise:
  lda #$FF
RiseStore:
  sta VIA_ORA                           ; PA0 rises
  bra Next

; ==== The tables ========================================================================================================
.segment "IDENT"
Ident:
.repeat 256, i
  .byte i
.endrepeat

.segment "PAGES"
.repeat LAST_PAGE - FIRST_PAGE + 1, p
  .res 256, FIRST_PAGE + p
.endrepeat

.segment "VECTORS"
  .word OnNmi, Reset, OnIrq

; ---- Link-time checks ------------------------------------------------------------------------------------------------
.assert __LOOP_SIZE__ < 256, lderror, "the loop must fit in one page, so no branch crosses one"
.assert __LOOP_RUN__ = $0200, lderror, "the loop runs at $0200"
.assert <Ident = 0, lderror, "Ident must be page-aligned, so cmp Ident,x crosses no page"
