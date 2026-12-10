AC6502-ACE
========

![6502-ACE.png](./Images/6502-ACE.png)

*A render of the ACE Board Rev 1.1 with the ACE SD Adapter. Photos of real builds are under [Photos](#photos).*

An **AC6502** retro-style 8-bit computer based on the **65C02** microprocessor.

> 📖 **Guide:** [AC6502 Documentation](https://acwright.github.io/6502-DOCS/) — the user's and programmer's guide for the whole family.
> Start with [Your ACE](https://acwright.github.io/6502-DOCS/your-ace), the tour of this board.

---

**Building one? Every part you need, with supplier numbers and known issues, is in [BOM.md](BOM.md).**

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Systems](#systems)
- [Software](#software)
- [Hardware](#hardware)
  - [ACE Board](#ace-board)
    - [The RTC](#the-rtc)
    - [Known limits](#known-limits)
  - [ACE CF Adapter](#ace-cf-adapter)
  - [ACE RAM Patch](#ace-ram-patch)
  - [ACE Alliance RAM Patch](#ace-alliance-ram-patch)
- [Which revision to make](#which-revision-to-make)
- [Works with the stock BIOS](#works-with-the-stock-bios)
- [Firmware](#firmware)
  - [Video card](#video-card)
  - [AB Controller](#ab-controller)
  - [ASDA Controller](#asda-controller)
- [Photos](#photos)
- [CAD](#cad)
- [Production](#production)
- [Schematics](#schematics)
- [Shared lines](#shared-lines)
- [Extra pins: `EXP0`–`EXP3` and `HRDB`](#extra-pins-exp0exp3-and-hrdb)
- [Jumpers](#jumpers)
- [Off-board headers](#off-board-headers)
- [Docs](#docs)
- [Checking the schematics](#checking-the-schematics)
- [Checking the banked RAM](#checking-the-banked-ram)
- [Libraries](#libraries)
- [Bill of Materials](#bill-of-materials)
- [License](#license)

---

## Overview

The AC6502 ecosystem is a family of open-source, 65C02-based computers sharing a common architecture, memory map, and [BIOS](https://github.com/AC6502/AC6502-BIOS). Each computer in the family is purpose-built for a different use case but runs the same software and firmware.

The **ACE** (All-in-one Computer Experience) is a complete, self-contained 65C02 computer on a single PCB. It integrates everything found across the COB's modular cards — CPU, memory, video, audio, storage, serial, GPIO, RTC, and keyboard controller — onto one board, delivering the full experience without a backplane or expansion cards.

## Architecture

All AC6502 computers share:

- **CPU**: 65C02 (or accurate emulation)
- **Memory**: 32KB RAM + 32KB ROM, with optional banked RAM expansion
- **Memory Map**: Standardized across the ecosystem — zero page, stack, I/O space ($8000–$9FFF), system ROM, and interrupt vectors at $FFFA–$FFFF
- **Bus**: 16-bit address bus, 8-bit bidirectional data bus, standard 65C02 control signals (RW, PHI2, RESET, IRQ, NMI, RDY, SYNC)
- **BIOS**: A common [BIOS](https://github.com/AC6502/AC6502-BIOS) provides the kernel, monitor, and BASIC interpreter across all systems

## Systems

| Project | Description |
|---------|-------------|
| [AC6502-ACE](https://github.com/AC6502/AC6502-ACE) | All-in-one Computer Experience — A single board computer (YOU ARE HERE) |
| [AC6502-COB](https://github.com/AC6502/AC6502-COB) | Computer On a Backplane — Modular desktop computer with expandable card slots |
| [AC6502-DEV](https://github.com/AC6502/AC6502-DEV) | Development Environment Vehicle — Emulation-based dev system |
| [AC6502-KIM](https://github.com/AC6502/AC6502-KIM) | Keypad Input Monitor - KIM-1 inspired minimal computer |
| [AC6502-VCS](https://github.com/AC6502/AC6502-VCS) | Video Computer System — Cartridge-based retro gaming console |

## Software

| Project | Description |
|---------|-------------|
| [AC6502-BIOS](https://github.com/AC6502/AC6502-BIOS) | The shared BIOS (kernel, monitor, BASIC) for all AC6502 computers |
| [6502-PICOVDP](https://github.com/AC6502/AC6502-PICOVDP) | Firmware for the ACE's video card, on a PICO9918 PRO v2.0 |
| [6502-EMULATOR](https://github.com/acwright/6502-EMULATOR) | Emulator for the whole family — desktop app, browser build, and a command line for scripted runs |
| [AC6502-PRG](https://github.com/AC6502/AC6502-PRG) | Template project for writing assembly language programs |
| [AC6502-CRT](https://github.com/AC6502/AC6502-CRT) | Template project for writing assembly language cartridges |
| [AC6502-ASM](https://github.com/AC6502/AC6502-ASM) | Assembly language example programs and demos |
| [AC6502-BAS](https://github.com/AC6502/AC6502-BAS) | BASIC program listings |
| [AC6502-WOZMON](https://github.com/AC6502/AC6502-WOZMON) | Wozmon as a standalone ROM |
| [AC6502-NOP](https://github.com/AC6502/AC6502-NOP) | An all-NOP ROM, for probing a board during bring-up |
| [6502-DOCS](https://github.com/acwright/6502-DOCS) | The documentation site — the guide, the printable reference cards, branding and label artwork |
| [cffs](https://github.com/AC6502/AC6502-CFFS) | Builds CompactFlash disk images for the BIOS filesystem |
| [bastok](https://github.com/AC6502/AC6502-BASTOK) | Tokenizes BASIC listings into `.prg` images, and back |
| [bin2woz](https://github.com/acwright/bin2woz) | Converts a binary into a Wozmon serial upload |

## Hardware

This repository contains KiCad 7.0+ PCB designs for the ACE board.

### ACE Board
`Hardware/ACE Board/`

The single integrated board hosting the W65C02S CPU and all peripherals. Provides:

- **CPU**: W65C02S running at 1 MHz
- **RAM**: 32KB SRAM (62256) + Optional 512K banked SRAM (AS6C4008)
- **ROM**: 32KB EEPROM (28C256)
- **Video**: PICO9918 PRO v2.0 running [6502-PICOVDP](https://github.com/AC6502/AC6502-PICOVDP) (VGA 640×480); see [Video card](#video-card). The silkscreen and the BOM's value field say `Pico9918A`
- **Audio**: ARMSID SID chip emulator (3-voice synthesis, RCA output)
- **Storage**: Storage adapter socket
- **Serial**: R6551AP ACIA with MAX238 level shifter (RS-232 via DB9, 50–19200 baud). Male DB-9 wired
  as **DTE**, like a PC, so reaching a laptop needs a **null-modem** cable. `RTS`, `DTR` and `DSR`
  always reach the cable; the `CTS EN` and `DCD EN` jumpers (J2 and J4) pick ground or the cable for
  those two inputs — **both default to ground**
- **GPIO**: 65C22 VIA (20 GPIO pins, 2× 16-bit timers, shift register)
- **RTC**: DS1511Y real-time clock with battery-backed NVRAM. Any revision also takes the RTC Adapter, and Rev 1.1 a DS1501; see [The RTC](#the-rtc)
- **Keyboard Controller**: ATmega1284 running AB Controller firmware
- **Input**: PS/2 keyboard connector and 8×8 keyboard matrix header
- **Joystick**: Two Atari 2600-compatible joystick ports (JOYSTICK A on VIA PORT A and JOYSTICK B on VIA PORT B, `J6` and `J8`), read as `JOY(2)` and `JOY(1)` respectively. The same lines are on the box headers `J10` (PORT A) and `J9` (PORT B), which take a [GPIO Helper](https://github.com/AC6502/AC6502-COB) as a joystick instead, joined by its J1 (PORT A)
- **Clock**: 16 MHz DIP-14 full can oscillator (X1); drives the ATmega1284 at 16 MHz and, through the 74HC163 divider (U5), the 65C02, VIA, ACIA and SID at 1 MHz, the speed every AC6502 is tested at. The PHI2 SELECT jumper (J1) offers 2 MHz on pins 2 and 3.
  - **Rev 1.0: keep J1 on 1 MHz** (pins 1 and 2). Its SID is clocked from the 1 MHz output whatever J1 says, so at 2 MHz it answers only every other CPU cycle.
  - **Rev 1.1: 2 MHz is an option at the builder's risk.** The CPU, VIA, ACIA and SID all follow J1. The limit the 2 MHz tests found, on 2026-11-11, is the RAM at U7: an Alliance AS6C62256 there misread at 2 MHz with one lot of 74HC00 at U14, the gate that makes `RB` and `WB`, and the Hitachi HM62256LP-70 read clean with the same 74HC00. The parts list orders the Hitachi for both revisions (2026-11-28), with a 74HC00 at U14. The cause of the Alliance's misreads isn't known. A made Rev 1.0 with an Alliance can misread at 1 MHz too: see the RAM row in [BOM.md's Known issues](BOM.md#known-issues). The R6551AP is rated for 2 MHz, with no margin, and read back clean at that speed. BIOS 2.1.0 finds the CompactFlash card at boot at 2 MHz, and reads and writes it clean there (tested on Rev 1.0 with the 74HCT00 at U14, 2026-11-12); BIOS 2.0.x misses the card at boot at 2 MHz.

**The serial handshake jumpers.** `CTS EN` and `DCD EN` (J2 and J4) both default to **ground**, and
that is how the boards were built. Ground means the line is permanently asserted, so the ACIA can
always send and always receive. Moved to the cable, they do real work — measured on a real R6551 in
2026: `CTS` high stops the transmitter dead and `DCD` high stops the receiver, losing the byte that
arrives. A board jumpered to the cable and plugged into something that does not assert those lines
shows no banner and no echo at all, and looks broken when it is not.
- **Reset**: Manual reset button (SW70, just above <kbd>Esc</kbd>) connected to the ATmega1284, which also provides power-on reset to the 65C02
- **Power**: 5V DC via barrel jack, center-positive only. The jack goes straight to the power switch, so `VCC` gets the full 5 V, and nothing protects the board from a reversed supply

**Cards on `CART` and `BUS`.** `IRQB`, `NMIB` and `RESB` are shared by several devices on the board and by
anything plugged into `CART` and `BUS` (J17 and J18). A card may only pull
those lines low, open-drain, and must never drive them high: a device that drives a shared line high holds it
there against every other device that pulls it low. A video card built around a pico9918 has the same `/INT`
problem as U3, and needs the same diode on the card.

#### The RTC

U18 is the real-time clock, with 256 bytes of battery-backed NVRAM. The DS1511Y is a DS1501 with its 32.768 kHz
crystal and a lithium cell built into one module: the same registers and pinout, so the BIOS runs either. The
[RTC Adapter](https://github.com/AC6502/AC6502-COB#adapters), in AC6502-COB, is a DS1501 and its crystal on a plug that fits any revision's socket, for less. Rev 1.1
also puts the crystal on the board (`Y2`), so its socket takes the bare chip too:

| Rev | DS1511Y | RTC Adapter | DS1501 (DIP) |
|---|---|---|---|
| 1.0 | Yes, the part it was made and tested with | Yes, untested | No: it has no crystal |
| 1.1 | Yes | Yes, untested | Yes, untested |

With the RTC Adapter or a DS1501:
- **Keep the CR2032 fitted** (`BT1`). It is the DS1501's only backup, so taking it out loses the time and the NVRAM.
  A DS1511Y has its own cell as well.
- **Use BIOS 1.8 or 2.2.0 or later.** A new DS1501 may start with its Crystal Select bit set, and then it runs slow
  on the 6 pF crystal; the BIOS clears the bit at every boot from those releases on
  ([AC6502-BIOS #4](https://github.com/AC6502/AC6502-BIOS/issues/4)).
- **The DS1501YN+, the DIP chip, is not for new designs** (NRND). Digi-Key lists it (2026-11-20); Mouser doesn't. The
  RTC Adapter's DS1501YZN+, in SOIC, is active.

#### Known limits

- **The SID probe:** BIOS 2.0.x missed the SID (an ARMSID) at 1 MHz about once in a dozen boots, because it read voice 3 only once. BIOS 2.1.0 reads it several times: on 2026-11-12 it found the ARMSID on 10 boots of 10, and with IO7 switched off on IO ENABLE (SW69) found no SID on 10 of 10. Use 2.1.0 or later.
- **The CompactFlash probe:** BIOS 2.0.x waited for the card with a loop counted in CPU cycles, about 851 ms at 1 MHz and half that at 2 MHz, so a slow card could be missed. BIOS 2.1.0 passes over an empty slot at once and otherwise waits up to 3.0 s at 1 MHz (1.5 s at 2 MHz). A Promaster 128 MB card is ready in about 434 ms.

### ACE CF Adapter
`Hardware/ACE CF Adapter/`

A CompactFlash adapter board that connects to the Storage header on the ACE Board. Provides:

- **Interface**: 8-bit IDE (True IDE) mode
- **Storage**: CompactFlash socket. The BIOS filesystem divides the card into 256 disk banks of 1 MB each, so 256 MB is the usable capacity regardless of the card fitted
- **Revisions**: Rev 1.0 is the board on sale, and its silkscreen says `J21` for STORAGE and `J3` for the CF socket. See the [revision history](REVISIONS.md#ace-cf-adapter)

### ACE RAM Patch
`Hardware/ACE RAM Patch/`

A patch board for Rev 1.0 of the ACE Board that corrects the extended RAM (banked SRAM) decoding, with the same logic as Rev 1.1. U12 and U13 come off the ACE, chips and sockets, and the patch is soldered underneath in their place. Provides:

- **Fix**: `LOADL` and `LOADH` go high only on a write to the bank register, `$83FF` or `$87FF`, while PHI2 is high. Rev 1.0 pulsed both latches whenever the bus was idle, and the first patch (Rev 1.0) fixed that but still loaded a latch on any write to `$8300`–`$83FE` and `$80FF`–`$82FF` (and the same in the `$8400` window)
- **Interface**: two DIP-14 footprints of pin headers, J1 into U12's holes and J2 into U13's, soldered on both boards. The patch mounts front side up under the ACE, so its layout is not mirrored; U13's pin 1 is 23.00 mm from U12's pin 1 along the row
- **Layout**: U1, J1, J2 and U2 in one row, 92.6 × 13.1 mm. J1 and J2 are on the front, facing the ACE; U1 (74HC00) and U2 (74HC02) are on the back, hanging below, so trim their leads flush on the front. The patch hangs about 8.5 mm below the ACE: the header, the board, and the chips
- **Rev 1.1**: replaces the Rev 1.0 patch, which plugged into U13 alone
- **Status**: Rev 1.1 is verified on hardware. Its decode passes `Tests/check-schematics.mjs`, and on 2026-11-03 an ACE Board Rev 1.0 with the patch fitted passed `node Tests/check-ram.mjs --expect FF` with every card in place: `HW_PRESENT` read `$FF` after each of 10 restarts, each latch loaded only on its own address, and every bank of both windows held its own patterns, with 0 failures in 3 runs. The same board had 0 failures in 3 runs without the video card and the CF Adapter, reading `$77`. Without the patch, a Rev 1.0 reads `$FD`, because the BIOS doesn't find the `$8400` window. See [Checking the banked RAM](#checking-the-banked-ram)

### ACE Alliance RAM Patch
`Hardware/ACE Alliance RAM Patch/`

A patch board that runs an Alliance AS6C62256 as the ACE Board's 32 KB RAM, with the RAM's data pins behind a buffer. It plugs into U7's socket in place of the RAM, which moves to the patch's own socket. U7 is in the same place on Rev 1.0 and Rev 1.1, so it fits either. Provides:

- **Buffer**: the RAM's D0–D7 reach the bus through a 74HCT245 (U2), and every other pin of U7's socket passes straight through to the RAM. A 74HC00 (U3) makes the buffer's controls from U7's own signals: the buffer is on only while the RAM is selected and `RB` or `WB` is low, and it drives the bus only during a read. The 74HCT245's TTL inputs take the Alliance's high outputs, which the Alliance guarantees only to 2.4 V
- **Interface**: J1, a DIP-28 plug of 2.54 mm machined round pins, into U7's socket, with J1's pin 1 in U7's pin 1 (`PIN 1 = U7 PIN 1` on the silkscreen). The RAM's socket, U1, sits 5.08 mm to the right of J1, so its pins fall between J1's: solder J1 first and trim it flush, as the [build notes](BOM.md#build-notes) say
- **Layout**: 48.5 × 37.6 mm, over U7 and reaching right across U20
- **Status**: Rev 1.0 is tested: on 2026-12-09 it ran the ACE at 2 MHz with an Alliance in its socket, and an Alliance that misread under the bench test programs directly in U7 read clean on it ([Bench/LOG.md](Bench/LOG.md)). Why the Alliance misreads there isn't known. The ACE Board's parts list orders the Hitachi HM62256LP-70 for U7, which goes in U7's socket with no patch

<!-- Which revision to make: generated by Tools/revision-audit/register.py from Tools/data/orders.json. Edit that file, not this section. -->
## Which revision to make

**Make the newest revision of a board, and check its label first.** The table below gives each board's newest revision. A newer revision fixes what was found on the older ones. Every revision, old and new, is in [REVISIONS.md](REVISIONS.md), with what changed in each.

Each revision carries one of three labels:

- **Tested:** This revision was built and tested.
- **Proven design:** Not built at this revision, but its circuit is proven. Either it is a tested revision's circuit, or each change copies a circuit built and tested on another board or on the bench, or is a textbook circuit that leaves everything the tested revision does as it was. Any other change is silkscreen text, part values, mounting holes, outline clean-up, parts moved a fraction of a millimetre onto their grid, capacitor pitch, socket outlines, a footprint swap with the same holes, a solder jumper's default, the solder mask or paste at a card edge, or tracks rerouted or pours refilled with DRC and the netlist check passing. A builder can treat it as tested.
- **Untested:** The circuit, the power path or the layout changed in a way that only a built board proves, or the board has never been built at all.

[BOM.md](BOM.md) has the parts for every revision, and its known issues.

| Board | Newest revision | Label | Why |
|---|---|---|---|
| ACE Alliance RAM Patch | 1.0 | **Tested** | Built and tested. |
| ACE Board | 1.1 | **Proven design** | Each change is a circuit already tested on a Rev 1.0: the ACE RAM Patch 1.1's bank-latch decode and the video card's `/INT` diode, both run on the bench, the ACIA's crystal jumpers, which ship open, and the GPIO Card's interrupt diode and jumper at the VIA, shipped bridged. The audio jack's pins are put right, `SOB` is tied high, the pull-ups are 10k, and the tracks are rerouted, with the decode check passing. The DS1501 option at U18, with its crystal `Y2`, is untested, and so are the 10k pull-ups on the PS/2 lines, a textbook circuit. |
| ACE CF Adapter | 1.1 | **Proven design** | The same circuit as the tested Rev 1.0, renumbered and in surface-mount parts for JLCPCB assembly. The new LCSC socket fits the same footprint, but no board has been built with it yet. |
| ACE RAM Patch | 1.1 | **Tested** | Built and tested on an ACE Board Rev 1.0, 2026-11-03. |
| ACE SD Adapter Bottom | 1.1 | **Tested** | Built and tested. |
| ACE SD Adapter Top | 1.1 | **Tested** | Built and tested. |
<!-- End of which revision to make -->

<!-- Stock BIOS: generated by Tools/bios/gen.py from Tools/data/bios.json. Edit that file, not this section. -->
## Works with the stock BIOS

Whether each board works with the stock BIOS, and what it takes if not. The stock BIOS for the ACE is **BIOS 2.x**, from the `main` branch of [AC6502-BIOS](https://github.com/AC6502/AC6502-BIOS). The other machines run BIOS 1.x, for a TMS9918A. The BIOS looks for each card in its own 1 KB window at boot, and uses only what it finds.

- **Compatible:** the BIOS finds the board and uses it, built from its parts list with the jumpers the [Jumpers](#jumpers) table gives. A card counts only on the window the BIOS expects; on another window it's the builder's experiment.
- **After a step:** it works once the builder does what the entry names, beyond the parts list and the jumpers.
- **Not used by the BIOS:** safe beside it, but your own software drives it.
- **Nothing to support:** the board has no registers for the BIOS to find, such as a backplane, a helper behind a card, or a cartridge's programmer.

| Board | Rev | Stock BIOS | Why | Source |
|---|---|---|---|---|
| ACE Alliance RAM Patch | 1.0 | **Nothing to support** | No registers of its own: it carries the 32 KB RAM at `$0000`–`$7FFF` in U7's socket, which the BIOS uses as it uses a RAM fitted there directly. On an ACE with BIOS 2.2.0 at 2 MHz the BIOS and BASIC run with an Alliance on it. | Its design (owner, 2026-11-28); bench, 2026-12-09 |
| ACE Board | 1.0 | **After a step** | Fit the ACE RAM Patch Rev 1.1 in place of U12 and U13, or the BIOS doesn't find the `$8400` RAM window; and fit the video card's `/INT` diode, or a PICO9918 PRO holds `IRQB` high and the keyboard and serial input are dead. The build notes in [BOM.md](BOM.md#build-notes) have both. The RTC Adapter at U18 in place of the DS1511Y needs BIOS 2.2.0 or later, which clears the DS1501's Crystal Select bit ([AC6502-BIOS #4](https://github.com/AC6502/AC6502-BIOS/issues/4)); see [The RTC](#the-rtc). | Bench, 2026-11-03: `HW_PRESENT` reads `$FD` without the patch and `$FF` with it (see [ACE RAM Patch](#ace-ram-patch)); BOM.md build notes |
| ACE Board | 1.1 | **Compatible** | The BIOS finds everything on the board: the banked RAM in both windows, the RTC, the CompactFlash slot, the serial port, the VIA, the SID and a PICO9918 PRO running 6502-PICOVDP. Rev 1.1 has the RAM Patch's decode and the `/INT` diode on the board. Not yet built: its label is in [Which revision to make](#which-revision-to-make). The RTC Adapter or a DS1501 at U18 in place of the DS1511Y needs BIOS 2.2.0 or later, which clears the DS1501's Crystal Select bit ([AC6502-BIOS #4](https://github.com/AC6502/AC6502-BIOS/issues/4)); see [The RTC](#the-rtc). | BIOS 2.x `Kernal.asm` probes; the decode by `Tests/check-schematics.mjs` |
| ACE CF Adapter | 1.0, 1.1 | **Compatible** | Its CompactFlash card answers in IO 4 (`$8C00`), where the BIOS's storage probe looks, and `LOAD`, `SAVE` and `DIR` use it. | BIOS 2.x `Kernal.asm` `StInit`; bench, 2026-11-12: `CF` on the boot line |
| ACE RAM Patch | 1.0 | **Nothing to support** | No registers of its own: it replaces the ACE Board 1.0's bank decode. Its decode is wrong, so don't fit one. The BIOS's probe still passes with it, because the probe tests only banks 0 and 1. | [Checking the banked RAM](#checking-the-banked-ram); BOM.md build notes |
| ACE RAM Patch | 1.1 | **Nothing to support** | No registers of its own: it is the ACE Board 1.0's corrected bank decode. With it fitted, the BIOS finds both RAM windows. | Bench, 2026-11-03: `HW_PRESENT` `$FF` on 10 boots of 10 |
| ACE SD Adapter Bottom | 1.1 | **Compatible** | Designed for it: the board answers in IO 4 (`$8C00`) as the ACE CF Adapter's CompactFlash card does, so the BIOS uses its SD card, or its built-in drive, with no change. On an ACE with BIOS 2.2.0, at 1 and 2 MHz, the BIOS finds it at boot, and `LOAD`, `SAVE`, `DIR` and `FORMAT` work on both. | Its design (owner, 2026-11-15); bench, 2026-12-08 and 9 |
| ACE SD Adapter Top | 1.1 | **Nothing to support** | No registers of its own: it carries the ACE SD Adapter Bottom's SD card socket and LEDs, stacked on it. | Its design (owner, 2026-11-19) |

<!-- End of stock BIOS -->

## Firmware

This repository contains firmware for the ACE: [PlatformIO](https://platformio.org/)-based for the ACE board's keyboard controller, and built with the [Raspberry Pi Pico SDK](https://github.com/raspberrypi/pico-sdk) for the ACE SD Adapter's Raspberry Pi Pico 2. The video card's firmware is [6502-PICOVDP](https://github.com/AC6502/AC6502-PICOVDP), and the ROM is [AC6502-BIOS](https://github.com/AC6502/AC6502-BIOS).

### Video card

The ACE runs a PICO9918 PRO v2.0 (RP2354A) with 6502-PICOVDP, and BIOS 2.x. RP2040 PICO9918 boards (v1.x) can't run 6502-PICOVDP.

1. **Fit the `MDE1` pin:** solder one 0.1″ header pin into the PRO's `MDE1` pad.
2. **Optionally, back up the stock firmware** from BOOTSEL: `picotool save -a stock.bin`. To restore it later, `picotool load -v -x stock.bin`. The backup has been made on a PRO; the restore is picotool's ordinary load and hasn't been tried.
3. **Flash 6502-PICOVDP:** download `picovdp-v1.0.0.uf2` from the [v1.0.0 release](https://github.com/AC6502/AC6502-PICOVDP/releases/tag/v1.0.0) (SHA-256 `0b74cd9875cbffc46de7ec48a9bb6e0d4a76a3e796d2563615e17e6bed94afd5`). Hold BOOT, connect USB-C, and run `picotool load -v -x -f picovdp-v1.0.0.uf2`. The release build has no USB of its own, so every update needs BOOT again. The card can be flashed in the ACE's socket with the ACE switched off.
4. **Burn BIOS 2.x to U8.** The ACE was tested with `v2.0.2`.
5. **Check the first boot:** the AC6502 logo, then `AC6502 BIOS v2.2`, `BASIC v2.0 30718 BYTES FREE` and `RAM RTC CF SER VIA SID VDP`, at power-on and after the reset button (SW70). If `VDP` is missing from that line, the card isn't running 6502-PICOVDP.
6. **Check the `MDE1` pin** from BASIC: `POKE 39939,4:POKE 39939,142:PRINT PEEK(39939):POKE 39939,0:POKE 39939,142` prints 172.

On Rev 1.0, fit the `/INT` diode first (see [Building a Rev 1.0](BOM.md#build-notes)).

### AB Controller
`Firmware/AB Controller/`

Firmware for the ATmega1284 keyboard controller on the ACE board. Provides:

- Dual keyboard input: PS/2 and 8×8 matrix keyboard simultaneously
- PS/2 scancode to ASCII conversion
- Matrix keyboard scanning with hardware debouncing
- Modifier key support: Shift (symbols/punctuation) and Ctrl (control codes)
- Buffered output via 65C22 VIA with CA1/CB1 data-ready strobes
- Independent enable/disable for PS/2 and matrix inputs, releasing PORT A / PORT B so the 6502 can read the joysticks that share them
- 6502 reset control: pulls `RESB` low on PC7, open-drain, holding the CPU in reset for ~250 ms at power-on, and debounces the reset button on PC0
- Optional jiffy clock: pulses `NMIB` low from the RTC's `SQW` output, open-drain; compiled out unless `ENABLE_SQW` is defined. The `ENABLE_SQW` build compiles, but hasn't been run on hardware

See [Firmware/AB Controller/README.md](./Firmware/AB%20Controller/README.md) for setup and usage instructions.

### ASDA Controller
`Firmware/ASDA Controller/`

Firmware for the Raspberry Pi Pico 2 on the ACE SD Adapter 1.1, on its Bottom board, version 1.0.0. The adapter answers on the `STORAGE` header as the ACE CF Adapter's CompactFlash card does, so the stock BIOS can use an SD card, or the adapter's built-in flash drive when no SD card is in. `ASDA Controller.uf2` in the folder is the build to flash: lift the Top off, hold the Pico 2's BOOTSEL button, plug it into a computer, and copy the file onto the drive that appears.

**Tested on an adapter.** On an ACE with the stock BIOS 2.2.0, on 2026-12-08 and 9, at 1 and 2 MHz, the first ACE SD Adapter was found at boot, and `FORMAT`, `SAVE`, `LOAD` and `DIR` worked on its built-in drive and on an SD card, every file reading back byte for byte ([Bench/LOG.md](Bench/LOG.md)). The Storage Card Pro 1.1 in [AC6502-COB](https://github.com/AC6502/AC6502-COB) has the same circuit, and its SCP Controller is a copy of this firmware.

See [Firmware/ASDA Controller/README.md](./Firmware/ASDA%20Controller/README.md) for what it does, flashing it safely, its USB diagnostic port and building it.

## Photos

Photos of the ACE as it was built. They're in `Images/Photos/`, a folder for each revision, and each is named for the build it shows, since some are of builds that have changed since. The picture at the top of this README is a render.

- **[ACE](Images/Photos/Rev%201.0/ACE.png)** (Rev 1.0): An ACE Board Rev 1.0, built: the board with its keyboard and the CompactFlash adapter.

## CAD
`CAD/`

3D-printable enclosure bases and laser-cut top panels for the ACE system.

**Board images** are in `CAD/Images/<Board>/Rev X/`, all on white, and show a board in up to three states. `Front.png` and `Back.png` show it fully populated, with every part fitted. `Front SMD.png` and `Back SMD.png` show it as it comes from the factory, with only the surface-mount parts JLCPCB fits (the parts its `bom.csv` gives an LCSC number); a board with none has no SMD images. `Front PCB.png` and `Back PCB.png` show the bare board with no parts. All are framed the same way, so each lines up with its `Front.png` or `Back.png`. Every image is a 3D render at the same size, with the black solder mask and white silkscreen the boards are made with.

**Top panels are versioned by board revision**, like `Hardware/`: `CAD/Tops/<Board>/Rev X/`. Each revision has its own complete folder, even when two revisions share the same files. `Parts/` holds the parts for a whole computer, not for one board, each in its own folder (`Parts/ACE Single-Board Plate/`, `Parts/Corner/`, `Parts/Keyboard Jig/`), so it isn't versioned; a part kept in more than one repository, such as the Corner or the Keyboard Jig, is the same file in each. `Drawings/` holds the drawings: the plate's mounting drawing and the parts' dimensioned drawings.

The base plate is the **ACE Single-Board Plate**, in [`CAD/Parts/ACE Single-Board Plate/`](CAD/Parts/ACE%20Single-Board%20Plate/). Its [mounting drawing](CAD/Drawings/ACE%20Single-Board%20Plate%20Mounting%20Drawing.png) ([SVG](CAD/Drawings/ACE%20Single-Board%20Plate%20Mounting%20Drawing.svg)) shows where the ACE Board and the ACE SD Adapter mount on the base plate, with every hole's position and the hardware the build needs. The ACE CF Adapter fits in the SD Adapter's place, on the same holes. The plate is a stack of three 3 mm acrylic layers.

Its [dimensioned drawing](CAD/Drawings/ACE%20Single-Board%20Plate%20Drawing.png) ([SVG](CAD/Drawings/ACE%20Single-Board%20Plate%20Drawing.svg)) is the plate as it is cut: its outline, every hole's position and size, and the material.

The **[keycap legends](CAD/Parts/Keycaps/ACE%20Keycaps.pdf)** ([SVG](CAD/Parts/Keycaps/ACE%20Keycaps.svg)) are a sheet to print at 100% for the ACE Board's keyboard: stickers for blank keycaps, or inserts for clear keycaps that take one. They're laid out like the keyboard and generated from its PCB, with each key's shifted character from the keyboard firmware.

The **[Keyboard Jig](CAD/Drawings/Keyboard%20Jig%20Drawing.png)** ([STL](CAD/Parts/Keyboard%20Jig/Keyboard%20Jig.stl)) is a printed plate that holds the keyboard's switches square while you solder them: a 14.5 mm square hole on every switch, screwed to the board through its mounting holes. It fits the ACE Board and the COB's Keyboard Helper, both revisions of each, and is generated from their PCBs.

The **printed parts** of the computer: the **Corner** ([drawing](CAD/Drawings/Corner%20Drawing.png), [STL](CAD/Parts/Corner/Corner.stl)), the **Reset Button** ([drawing](CAD/Drawings/Reset%20Button%20Drawing.png), [STL](CAD/Parts/Reset%20Button/Reset%20Button.stl)) the **VGA Adapter** ([drawing](CAD/Drawings/VGA%20Adapter%20Drawing.png), [STL](CAD/Parts/VGA%20Adapter/VGA%20Adapter.stl)) and the **HDMI SCART Adapter** ([drawing](CAD/Drawings/HDMI%20SCART%20Adapter%20Drawing.png), [STL](CAD/Parts/HDMI%20SCART%20Adapter/HDMI%20SCART%20Adapter.stl)). Each is made from the data file beside its STL, which lists its shape step by step.

**The pico9918's video adapter** sits in the notch in the ACE Board's back edge, held by one of two printed parts. The **VGA Adapter** holds the VGA adapter. The **HDMI SCART Adapter** goes in its place, on the same two screws and nuts, and holds the HDMI adapter (Digital A/V v1.1) or the SCART adapter (v1.3). Those two have the same screw holes, and two M3 × 6 nylon pan head screws and two nylon nuts hold either one. The HDMI adapter is deeper than the notch, so it stands 5.5 mm past the board's edge. Both parts fit the ACE Board 1.0 and 1.1, and both have been printed and fitted, the HDMI SCART Adapter with the HDMI adapter. The SCART adapter hasn't been tried in it.

**The plate's data** is a file beside its cut file, `ACE Single-Board Plate.json`: which boards go on the plate, at which revision, where each sits and which way round, and where the printed parts go. Each top's data is a file beside its cut file (`<Board> Top.json`, or an enclosure's `Top.json`): the top as it is cut, opening by opening, and when its drawing was approved. Each board's outline, holes and parts are in `CAD/Boards/`, measured once by `Tools/forge/forge measure "Board/Rev"`. `Tools/forge/forge make NAME` makes a part's cut file, STL, mock-up and drawing from that data. Edit the data, not the generated files. Beside each top is its mock-up, `<Board> Top Mockup.png`: the board rendered from above, to scale, with the top drawn over it as frosted acrylic, to see how the top lines up before cutting it. The SVGs are what a laser cutter takes. Beside each is its STL, the same part as one 3 mm layer, for a builder who prints the plate or a top instead (stretch it in the slicer for a thicker part). LightBurn and slicer files (`.lbrn2`, `.3mf`, `.bgcode`) are set up for one maker's machines and aren't kept in this repository.

## Production
`Production/`

[REVISIONS.md](REVISIONS.md) lists every board revision: whether it was made, its JLCPCB order, the commit it was made from, and what fits it.

JLCPCB-ready Gerber files and BOM/CPL for PCB fabrication and assembly.

## Schematics
`Schematics/`

PDF schematics for the ACE board.

## Shared lines

Five lines of the 6502 bus are shared by every board on it: `RESB`, `IRQB`, `NMIB`, `RDY` and `BE`. A board may pull one of these lines low, and nothing drives one high. Each line is held high by one 10kΩ pull-up resistor to VCC, on the board with the CPU: the ACE Board, the KIM Board, the VCS Board, the VCS Main Board, the COB CPU Card or CPU Card Pro, or the DEV Board. No other board has one. Two pull-ups on the same line would sit in parallel and lower its resistance, so a card that adds its own pull-up changes the machine for every other board. The VIAs and PIAs in the BOMs, the W65C22N and W65C21N, have open-drain interrupt outputs for this reason.

**Interrupt outputs.** Whatever drives `IRQB` or `NMIB` may only pull it low. Every board is drawn for the parts in its BOM and works as shipped, with no jumper to cut or bridge:

- **A part whose interrupt output is open-drain** (the W65C22N, W65C21N, W65C21S, R6551AP, DS1511Y, DS1501 and TMS9918A) drives the line directly, or through a diode with a solder jumper across it that ships bridged. The diode is fitted either way. To use a part that drives its interrupt high as well as low instead, such as a W65C22S or a replacement of your own, cut the jumper: the diode then lets the part only pull the line low. A board with no diode in the line can't take such a part. Of the two WDC port chips, only the VIA changes with its suffix: the W65C22S drives its interrupt both ways, but the W65C21S's two interrupt outputs are open-drain, as the W65C21N's are, so a PIA needs no diode.
- **A part that drives its interrupt high as well as low** (the pico9918, the VERA module, and a microcontroller such as the ATmega1284 or a Raspberry Pi Pico) reaches the line through a diode, a BAT85 or a 1N914, with its cathode toward the part. Where a solder jumper sits across that diode, it ships open. The diode is then the only path to the line, so fit it, and never bridge the jumper, because the part would then hold the line high against every other interrupt source.
- **A microcontroller wired to the line directly,** as on the ACE Board, the Mega Helper and the Flash Helper, drives it open-drain in its firmware: it sets the pin low or leaves it as an input, and never drives it high.

The *Jumpers* section below gives each board's interrupt jumper.

The same holds where a board has its own reset circuit. A reset switch, its timer and the transistor that pulls `RESB` low can be on any board, such as the COB Backplane Pro or the Clock Card, but the `RESB` pull-up is only ever on the board with the CPU. Each of those boards draws its pull-ups together, in one group on its schematic.

The DEV Board is the exception on `RESB`. It stands in for a Main Board, so it owns reset: its Reset button goes to the Teensy, and the Teensy drives `RESB` onto the bus through U3, a level shifter that only sends signals out, as it drives `PHI2`. U3 holds `RESB` high or low, so the DEV Board has no `RESB` pull-up, and nothing else on its bus may pull `RESB` low. Connect a DEV only to a passive backplane, never to the COB Backplane Pro, whose reset circuit would pull against U3.

**Not compatible with the DEV Board** (all COB boards, every revision):

- **RTC Card:** its clock chip can pull `RESB` low against U3. The DEV's clock is the Teensy's own.
- **Clock Card:** it drives `PHI2` and pulls `RESB` low, and U3 drives both.
- **Clock Helper:** it halts and steps a real CPU through `RDY`. The DEV Board has its own Run/Stop and Step buttons.
- **Blinkenlights Card:** the DEV's CPU and memory are inside the Teensy and their traffic stays there, so the LEDs wouldn't show the program running.
- **Mega Helper:** its Arduino Mega is wired to drive the bus, and the DEV Board can't let go of it.

The DEV Board can't release the bus, so `BE` is unsupported.

`SOB` is a CPU pin that isn't on the bus. It is tied to VCC, directly or through a 10kΩ resistor.

A few chips have a pull-up of their own inside the chip, such as an ATmega's reset pin. Where such a pin is wired to `RESB`, its pull-up of 30–60kΩ sits in parallel with the 10kΩ one. That's harmless, because whatever pulls `RESB` low can sink the extra current many times over.

A revision that doesn't follow this yet says so in its known issues in [BOM.md](BOM.md), with what to fit or remove.

## Extra pins: `EXP0`–`EXP3` and `HRDB`

`EXP` stands for "extra pin". Four pins of the 6502 bus are left for a builder's own use: pin 4 is `EXP1`, pin 6 is `EXP0`, pin 19 is `EXP3` and pin 21 is `EXP2`.

Pins 4 and 6 have a second job. A cartridge ties both of them to GND. That pulls `HRDB` ("High ROM disable bar", active low) low on the board with the ROM, which takes `$C000–$FFFF` away from the ROM so that the cartridge answers there instead. So in a build that uses cartridges, pins 4 and 6 are reserved for `HRDB`, and nothing else may drive them. They are free as `EXP1` and `EXP0` only in a build that never uses cartridges. `EXP2` and `EXP3` are always free.

How the boards treat pins 4 and 6:

- **The ACE Board, the KIM Board and the VCS Board** join them to their ROM's `HRDB` input, and their silk says `HRDB`. The VCS Main Board joins them the same way from Rev 1.1.
- **The COB Memory Card** joins them to its `HRDB` only through jumpers: fit two shunts on J2, or bridge JP1 and JP2, in a COB that takes cartridges. It is the only board with these jumpers, because the COB is the experimenter's build. The VCS Main Board Rev 1.0 had them too (J5, or JP3 and JP4); fit them, because the VCS always takes cartridges.
- **A cartridge** (the ROM Cart, the Flash Cart, the KIM Keypad Card) ties them to GND.
- **A board that only carries the bus through**, such as a backplane or a helper, calls them `EXP1` and `EXP0`, as its silk does, and a note on its schematic says what they carry.

<!-- Jumpers: generated by Tools/jumpers/gen.py from Tools/data/jumpers.json. Edit that file, not this section. -->
## Jumpers

Some boards have solder jumpers, and pin headers that take a shunt. The tables below give every one: what it's for, how the board is shipped, and what to do with it. The **Needed** column marks the ones that matter:

- **To run**: the board doesn't work until this is set. Set it before the first power-up.
- **For serial**, **For interrupts**, **For cartridges**: the board runs without it, but that feature doesn't.
- Blank: leave it as shipped unless you want what it offers.

Where a header needs a shunt, the board's BOM lists it.

**ACE Board**

| Rev | Jumper | What it's for | As shipped | What to do | Needed |
|---|---|---|---|---|---|
| 1.0 | J1 | `PHI2 SELECT`: the CPU clock, 1 MHz (pins 1 and 2) or 2 MHz (pins 2 and 3). | No shunt. | Fit the shunt on pins 1 and 2, 1 MHz: at 2 MHz the sound chip, whose clock is always 1 MHz, answers only every other cycle. With no shunt the CPU has no clock. | To run |
| 1.0, 1.1 | J2 | `CTS`: where the ACIA's `CTS` comes from. | No shunt. | Fit the shunt on pins 1 and 2, ground, as the boards are built. On pins 2 and 3 it takes `CTS` from the cable, and a cable that doesn't assert it stops the transmitter. With no shunt the input floats, and serial may not work. | For serial |
| 1.0, 1.1 | J4 | `DCD`: where the ACIA's `DCD` comes from. | No shunt. | Fit the shunt on pins 1 and 2, ground, as the boards are built. On pins 2 and 3 it takes `DCD` from the cable, and a cable that doesn't assert it stops the receiver. With no shunt the input floats, and serial may not work. | For serial |
| 1.1 | J1 | `PHI2 SELECT`: the CPU clock, 1 MHz (pins 1 and 2) or 2 MHz (pins 2 and 3). | No shunt. | Fit the shunt on pins 1 and 2, 1 MHz, the speed every AC6502 is tested at. Pins 2 and 3 run the CPU, VIA, ACIA and sound chip at 2 MHz together, at the builder's risk: see *Clock*. With no shunt the CPU has no clock. | To run |
| 1.1 | JP1, JP2 | Options for the ACIA's crystal: JP1 puts R38 (1M) across it, and JP2 adds C32 (22pF) to ground. | Both open. | Leave them open for the R6551AP, the part the board is tested with. Close both for a Rockwell R65C51P1 or R65C51P2, whose oscillator won't start on the bare crystal (an R65C51P2 ran clean this way on a Serial Card on 2026-11-11). A WDC W65C51 needs them closed too, but it's at the builder's risk: the stock BIOS doesn't work with it. |  |
| 1.1 | JP3 | Across D6, the diode in the W65C22N's interrupt line. | Bridged. | Leave it. The W65C22N's interrupt output is open-drain: it only pulls the line low, so the board works as shipped and D6 isn't needed. To fit a part that drives its interrupt high as well as low, such as a W65C22S, cut JP3 so the interrupt goes through D6. |  |

<!-- End of jumpers -->

<!-- Off-board headers: generated by Tools/offboard/gen.py from Tools/offboard/offboard.json, Tools/data/offboard.json and the PCB files. Edit those, not this section. -->
## Off-board headers

Some boards have small headers, such as `RESET SW`, `CLOCK ENBL SW`, `POWER LED` and `VCC`, that a standard build leaves empty. They are for a machine built into a full enclosure, which AC6502 doesn't offer today. In such a build, the parts a person handles are mounted on the case and wired to the board through these headers: the power jack, the switches, the LEDs and the keyboard. The matching parts on the board are then left off. For example, an ACE Board can sit inside a case with its power jack, power switch and key switches left off, and a Keyboard Helper as its keyboard.

To build a board for a case:

1. Fit the header, and wire the part on the case to it. The table says what goes on each pin.
2. Leave off the parts on the board that the table names. A button on the case can work beside the board's own button, but some parts, such as an LED that shares the board's resistor, can't share.
3. Set any jumper the table mentions. The [Jumpers](#jumpers) section has the rest.

The connector follows the kind of build. A single-board machine, the ACE Board, the KIM Board or the VCS Board, uses plain 2.54 mm pin headers, which are simpler and cheaper. A board in a multi-board machine, every COB board and the separate boards of the VCS, the DEV and the KIM, uses JST XH, the family's standard for these headers.

The table lists every off-board header on each board's newest revision, read from the board's PCB file.

| Board | Rev | Header | Label | Connector | What it's for | Leave off |
|---|---|---|---|---|---|---|
| ACE Board | 1.1 | J3 | `RESET SW` | Pin header, 1×2, 2.54 mm | A reset button on the case. The header is wired across SW70, the board's own reset button. | SW70, if the case covers it. Both buttons reset the machine if it stays. |
| ACE Board | 1.1 | J15 | `AUDIO` | Pin header, 1×2, 2.54 mm | Audio to a jack or an amplifier on the case: the same signal as J11 and J14, on pin 1, with ground on pin 2. | J11 and J14, if the case has its own jack. They can stay fitted beside it. |
| ACE Board | 1.1 | J19 | `VCC` | Pin header, 1×2, 2.54 mm | Power from a jack and a switch on the case: 5 V on pin 1, ground on pin 2. The header is on `VCC` itself, past SW68, the power switch. | J16, the barrel jack, and SW68, the power switch. Nothing on the board protects this header, so the case's supply must be a regulated 5 V, wired the right way around. |
| ACE Board | 1.1 | J20 | `POWER LED` | Pin header, 1×2, 2.54 mm | A power LED on the case: anode to pin 1 (`VCC`), cathode to pin 2, which runs through R26 to ground. | D1, the board's own power LED. It shares R26, so with both fitted each gets half the current. |
| ACE Board | 1.1 | J22 | `KEYBOARD` | Pin header, 1×16, 2.00 mm | The keyboard matrix: `PA0`–`PA7` on pins 1–8 and `PB0`–`PB7` on pins 9–16. A keyboard on the case, such as a Keyboard Helper, connects here. | The key switches, SW1–SW67. |

<!-- End of off-board headers -->

## Docs
`Docs/`

**Build guides** (PDF, for printing), one for each revision of the ACE, for the computer you are assembling:
- **[ACE Rev 1.0 Build Guide](Docs/Build%20Guide/Rev%201.0/ACE%20Build%20Guide.pdf)**: the ACE Board Rev 1.0, with the ACE RAM Patch Rev 1.1 and the ACE CF Adapter Rev 1.0. It has the work a Rev 1.0 needs beyond its bill of materials, step by step: the pull-up values, the ACIA, the supply capacitor, the `RESB` pull-up and firmware, the `/INT` diode's socket stack and fitting the ACE RAM Patch, followed by the boards, the jumpers, the programmed parts, the meter checks and the first power-on. An optional change 8 puts the SID on J1's clock, for 2 MHz, with one cut and one wire, and an optional change 9 turns the RCA jacks' wiring the right way round.
- **[ACE Rev 1.1 Build Guide](Docs/Build%20Guide/Rev%201.1/ACE%20Build%20Guide.pdf)**: the ACE Board Rev 1.1, with the ACE CF Adapter Rev 1.1 or the ACE SD Adapter Rev 1.1. Rev 1.1 needs no hand work, and the guide says so: it gives the parts that matter, the jumpers, the programmed parts, the meter check and the first power-on.

`Tools/forge/forge make guides` builds both (with `Tools/build-notes/`) from the boards' PCB files and the guides' sources in `Tools/data/build-notes/`.

**[Bench](Bench/README.md)**: the log of every bench session on the ACE, with the sessions' raw logs and tools, and what they found.

## Checking the schematics
`Tests/check-schematics.mjs`

The banked RAM's latch enables were wrong in Rev 1.0, and wrong again in a different way in the first RAM Patch, and both times the gates looked right on paper. This script checks the logic instead of reading it. It asks KiCad for each board's netlist, builds the glue logic from the gates it finds there, and drives every address, as a read and as a write, with PHI2 high and low and with a cartridge in and out. That is 524,288 bus states per board. For each one it compares every chip select, read and write strobe, and bank latch enable against the memory map, and checks that exactly one chip drives the data bus on a read and exactly one takes a write. A net that nothing drives counts as a failure, so a missing wire fails too.

It checks two boards: Rev 1.1, and Rev 1.0 with the ACE RAM Patch Rev 1.1 fitted. The patch's headers name the sockets they plug into (`74HC00 (U12)`), and the script pulls those chips and joins each header pin to its socket's net. For Rev 1.1 it also checks that the CPU, VIA, ACIA and SID all run from U5's 1 MHz output, that the video card's `/INT` reaches `IRQB` only through a diode, and that `RESB` has a pull-up.

Run it after any change to either schematic:

```sh
node Tests/check-schematics.mjs
```

It needs Node.js and KiCad's `kicad-cli`, which it finds on the `PATH`, at the macOS default location, or through a `KICAD_CLI` environment variable. It takes about 15 seconds, prints `ok` or `FAIL` for each check with example bus states for any failure, and exits non-zero on a failure.

## Checking the banked RAM
`Tests/check-ram.mjs`

`check-schematics.mjs` checks the logic as it is drawn. This script checks a built board, including its chips, its solder joints and, on a Rev 1.0, its ACE RAM Patch. It talks to the machine over the serial port. It restarts the machine ten times and reads `HW_PRESENT` after each boot, then loads `Tests/check-ram.asm` over XMODEM and runs it three times. The program does three things:

- **Marks every bank.** Each of the 256 banks in both windows gets a marker that names the bank.
- **Checks that each latch loads only on its own address.** With a bank selected, it writes a different value to every data address in the window, then reads every address, including the bank register. A latch that loaded by mistake would change the bank, and the markers would show it. It also checks that the other window's latch hasn't moved, and that a write to the bank register does change the bank, so a stuck latch can't pass.
- **Checks every byte.** It writes all 1023 data bytes of every bank in both windows, and only then reads them back, with three patterns. Two of the patterns are complements, so every bit is tested as both 0 and 1. The byte behind each bank register, `$83FF` and `$87FF`, isn't tested.

The boot probe alone can't confirm the decode fix. The BIOS tests only banks 0 and 1, so a machine with the first RAM Patch's decode still finds its RAM.

Connect the ACE's serial port, start it at BASIC's prompt on BIOS 2.x, and run:

```sh
node Tests/check-ram.mjs
```

With every card fitted, add `--expect FF` to require that exact `HW_PRESENT`. Without it, only the two RAM bits have to be set. `--port`, `--runs` and `--restarts` change the defaults; the top of the script lists them.

It needs Node.js, [cc65](https://cc65.github.io/) and `stty`, so it runs on macOS and Linux. It takes about four minutes, works with or without a video card, and exits non-zero on a failure. **It erases the BASIC program in memory and everything in the banked RAM.**

`Tests/check-ram-fault.cjs` shows that the test can fail. It runs the program on the [emulator](https://github.com/acwright/6502-EMULATOR) with a fault added to the emulated RAM card: the first RAM Patch's decode, a stuck latch bit, or a latch that never loads. Each fault has to produce failures. The file's header has the command.

## Libraries
`Libraries/`

Shared KiCad symbol and footprint libraries used across all AC6502 hardware projects, with their 3D models in `Models/`. A part is named for what it is and its shape, such as `RJ45 Jack LED` or `CR2032 Holder`, never for a manufacturer's part number, so a replacement part with the same footprint fits without renaming anything. The part numbers to buy are in [BOM.md](BOM.md). Every AC6502 repository carries the same copy of each part. The RP2350A and polarized inductor models come from Raspberry Pi's RP2350 minimal design, under the MIT licence in `Models/Raspberry Pi MIT License.txt`. The modules that plug into a chip's socket, the pico9918, the ARMSID and the DS1511Y, have no model anywhere, so theirs are made from the data file beside each (`Models/VDP Module DIP-40.json` and the others): their measurements, and their names written in the project's font. The keycaps' models (`Models/Keycap *.stpZ`, a cap for each width and colour and a legend for each key) are made from the keycap sheets' legends, so a keycap shows what its sheet prints.

## Bill of Materials

Every part for every board, by revision, is in **[BOM.md](BOM.md)**, with supplier numbers, known issues, build notes and files to upload to Digi-Key and Mouser. What changed in each revision, and what is known about each one, is in **[REVISIONS.md](REVISIONS.md)**.

## License

Hardware designs are released under the [CERN Open Hardware Licence Version 2 – Permissive](https://ohwr.org/cern_ohl_p_v2.txt).
Firmware is released under the MIT License — [AB Controller](./Firmware/AB%20Controller/LICENSE) and [ASDA Controller](./Firmware/ASDA%20Controller/LICENSE).
