# The ACE at 2 MHz

Can the machines run at 2 MHz, and if not, what gives way? The bench sessions of 2026-11-09 to 2026-11-12 asked
that of the ACE, with the KIM alongside. This file says what they found, and what later sessions changed about it. The
sessions are in [LOG.md](LOG.md), and the KIM's in AC6502-KIM's `Bench/LOG.md`.

**What still stands, from 2026-11-28:** every AC6502 is drawn, labelled and tested for a 1 MHz clock, and 2 MHz is an
option at the builder's risk on the ACE alone. The RAM at U7 is what gives way: the parts lists now order the Hitachi
HM62256LP-70 there, with a 74HC00 at U14 ([README.md](../README.md), *Clock*; [BOM.md](../BOM.md), *Known issues*).
What the Alliance RAM does at 2 MHz, and why, is in [ALLIANCE-RAM.md](ALLIANCE-RAM.md): it was measured on a scope
from 2026-11-23, and that record outranks this one, which rests on counts alone.

## The read fault, as first found (2026-11-10)

With no cart, at 2 MHz, `romreads` read one bit of the pointer byte that `lda (zp),y` fetches from RAM as 1 when it
should be 0: D5 on the ACE (page `$DF` read as `$FF`), D2 on the KIM (`$F3` as `$F7`). At 1 MHz the ACE read 0 in
about 134 million reads ([2026-11-09](LOG.md#2026-11-09--the-1-mb-carts-reads-steps-1-to-6)).

On the ACE, A/B/A within minutes, two runs each ([2026-11-10](LOG.md#2026-11-10--the-read-fault-at-2-mhz-the-ram-u14-and-a-soak)):

| U7 | U14 | `romreads` |
|---|---|---|
| the Alliance AS6C62256 (2303) | the ACE's own 74HC00, `63ANVHK E4` | 97, 102; then 1,023, 1,010; then 108, 65; then 157, 110 |
| the Hitachi HM62256LP-70 | `63ANVHK E4` | 0, 0; six more runs, all 0 |
| the 2303 | another 74HC00 lot, `54AG5VM G4` | 0, 0 |
| the 2303 | a 74HCT00, `18ANHYM G4` | 0, 0; then an hour's soak, six `romreads` and six `ramwrites`, all 0 |

So at the time the fault looked like a pair: an Alliance RAM with a 74HC00 lot that raises `RB` early after PHI2
falls, letting the RAM go before the CPU has latched the byte. The 74HCT00's TTL threshold makes it switch later,
which fitted. Two things never fitted: a hold margin should be the same at 1 MHz, which was clean; and no scope was
used, so the timing was a reading, not a measurement.

**Later sessions overturned the pair.** On 2026-11-21 the same misread showed at 1 MHz, with a CF card and the 1 MB
Flash Cart on the bus, and the 74HCT00 in U14. From 2026-11-23 the ACE failed with every 74HC00 lot, with the
74HCT00, and with a second CPU, and on the scope the RAM itself drove the wrong value while PHI2 was high
([ALLIANCE-RAM.md](ALLIANCE-RAM.md)). Only the Hitachi was never seen to fail.

**The rate wanders.** One failing pair gave about 100 a run, then about 1,000 half an hour later in the same socket,
then about 20 after a power cycle and the cables unplugged and replugged. So only A/B/A comparisons made within minutes
count, and a single run says little. Eliminated as the cause of the swings: J1's shunt, the VGA's earth path (the
ACE's ground floats at 42 V AC to mains earth with the VGA out, because its brick doesn't earth its output: plug
cables in with the brick out of the wall), the capture box, and the program.

## The other parts at 2 MHz

- **The ACIA.** The R6551AP read its registers back clean at 2 MHz, about a million reads of each condition. It's
  rated for 2 MHz, with no margin.
- **A CMOS ACIA.** The R65C51P2 gives no serial at all in the ACE's own socket, at either clock: its oscillator needs a
  1 MΩ feedback resistor and 22 pF that the ACE Board 1.0's bare crystal, Y1, doesn't have. On a COB Serial Card at
  IO5 with JP2 and JP3 closed it ran clean: 6.3 million register reads and 100 XMODEM loads, 0 errors
  ([2026-11-11](LOG.md#2026-11-11--the-flash-carts-at-1-mhz-with-the-74hct00-the-other-writes-and-an-r65c51p2)). The ACE
  Board 1.1 adds the two parts, open by default; the parts list stays on the R6551AP.
- **The SID.** On the ACE Board 1.0 the ARMSID's clock is U5's fixed 1 MHz tap, whatever J1 says, so at 2 MHz half
  its accesses miss. The build notes' change 8 and the Rev 1.1 put it on the CPU's PHI2. With change 8 at 2 MHz the
  BIOS finds the ARMSID and `SOUND` plays an octave up, as a real SID's pitch follows its clock
  ([2026-11-21](LOG.md#2026-11-21--the-serial-mirror-and-the-armsid-at-2-mhz)).
- **The CompactFlash card.** BIOS 2.0.x counted its wait for the card in CPU cycles, so at 2 MHz the limit halved and
  a slow card was missed at boot (`cfinit` brought it up afterwards). BIOS 2.1.0 waits a fixed time: at 2 MHz it found
  the card on every boot, and a 16 KB round trip read back with 0 bytes differing whichever clock wrote or read it
  ([2026-11-12](LOG.md#2026-11-12--bios-210-the-sid-probe-the-cf-probe-at-1-and-2-mhz-and-the-keyboard-settle-delay)).
- **The keyboard encoders.** `JOY()` gives the encoders 125 µs to let go of the port at 2 MHz, against their 100 µs;
  every read was right at both clocks with either keyboard busy (2026-11-12).
- **Serial under BIOS 1.6.** Old input once replayed after an XMODEM load at 2 MHz. 100 loads on 2026-11-10 gave no
  replay and no error, so it was closed as not reproduced.

## Writes

With the 74HCT00 in U14, `WB` ends a few nanoseconds later, which leaves every part less time to hold its written
byte. Every part that takes a write was checked at 1 MHz with SW69-6 closed: the banked RAM (three runs over every
byte of all 256 banks of both windows), the RTC's 256 bytes of memory (49,152 writes) and the CF card (512 KB written
and read back through the BIOS), all 0 wrong (2026-11-11).

## Not done

No 1 MHz margin was measured: no supply, clock or heat sweep, and no overnight soak. The KIM's 2 MHz work stopped at
`romreads` and one `busmargin`, and the COB at 2 MHz wasn't run.

## A side finding: the USB CF reader

The Mac's USB CompactFlash reader dropped D10 (CF pin 49) on reads and writes alike: its pin 50 was bent into pin 49's
hole. Every odd byte the Mac wrote to a card had bit 2 cleared, which showed on the ACE as names like `SPAB` for
`STAB`. The ACE read faithfully what the reader wrote. Verify every card written on the Mac by checksum.
