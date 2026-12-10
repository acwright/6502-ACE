# The ACE's firmware

This repository contains firmware for the ACE: [PlatformIO](https://platformio.org/)-based for the ACE board's keyboard controller, and built with the [Raspberry Pi Pico SDK](https://github.com/raspberrypi/pico-sdk) for the ACE SD Adapter's Raspberry Pi Pico 2. The video card's firmware is [AC6502-PICOVDP](https://github.com/AC6502/AC6502-PICOVDP), and the ROM is [AC6502-BIOS](https://github.com/AC6502/AC6502-BIOS).

## Video card

The ACE runs a PICO9918 PRO v2.0 (RP2354A) with AC6502-PICOVDP, and BIOS 2.x. RP2040 PICO9918 boards (v1.x) can't run AC6502-PICOVDP.

1. **Fit the `MDE1` pin:** solder one 0.1″ header pin into the PRO's `MDE1` pad.
2. **Optionally, back up the stock firmware** from BOOTSEL: `picotool save -a stock.bin`. To restore it later, `picotool load -v -x stock.bin`. The backup has been made on a PRO; the restore is picotool's ordinary load and hasn't been tried.
3. **Flash AC6502-PICOVDP:** download `picovdp-v1.0.0.uf2` from the [v1.0.0 release](https://github.com/AC6502/AC6502-PICOVDP/releases/tag/v1.0.0) (SHA-256 `0b74cd9875cbffc46de7ec48a9bb6e0d4a76a3e796d2563615e17e6bed94afd5`). Hold BOOT, connect USB-C, and run `picotool load -v -x -f picovdp-v1.0.0.uf2`. The release build has no USB of its own, so every update needs BOOT again. The card can be flashed in the ACE's socket with the ACE switched off.
4. **Burn BIOS 2.x to U8.** The ACE was tested with `v2.0.2`.
5. **Check the first boot:** the AC6502 logo, then `AC6502 BIOS v2.2`, `BASIC v2.0 30718 BYTES FREE` and `RAM RTC CF SER VIA SID VDP`, at power-on and after the reset button (SW70). If `VDP` is missing from that line, the card isn't running AC6502-PICOVDP.
6. **Check the `MDE1` pin** from BASIC: `POKE 39939,4:POKE 39939,142:PRINT PEEK(39939):POKE 39939,0:POKE 39939,142` prints 172.

On Rev 1.0, fit the `/INT` diode first (see [Building a Rev 1.0](../BOM.md#build-notes)).

## AB Controller
[`AB Controller/`](AB%20Controller/)

Firmware for the ATmega1284 keyboard controller on the ACE board. Provides:

- Dual keyboard input: PS/2 and 8×8 matrix keyboard simultaneously
- PS/2 scancode to ASCII conversion
- Matrix keyboard scanning with hardware debouncing
- Modifier key support: Shift (symbols/punctuation) and Ctrl (control codes)
- Buffered output via 65C22 VIA with CA1/CB1 data-ready strobes
- Independent enable/disable for PS/2 and matrix inputs, releasing PORT A / PORT B so the 6502 can read the joysticks that share them
- 6502 reset control: pulls `RESB` low on PC7, open-drain, holding the CPU in reset for ~250 ms at power-on, and debounces the reset button on PC0
- Optional jiffy clock: pulses `NMIB` low from the RTC's `SQW` output, open-drain; compiled out unless `ENABLE_SQW` is defined. The `ENABLE_SQW` build compiles, but hasn't been run on hardware

See [Firmware/AB Controller/README.md](AB%20Controller/README.md) for setup and usage instructions.

## ASDA Controller
[`ASDA Controller/`](ASDA%20Controller/)

Firmware for the Raspberry Pi Pico 2 on the ACE SD Adapter 1.1, on its Bottom board, version 1.0.0. The adapter answers on the `STORAGE` header as the ACE CF Adapter's CompactFlash card does, so the stock BIOS can use an SD card, or the adapter's built-in flash drive when no SD card is in. `ASDA Controller.uf2` in the folder is the build to flash: lift the Top off, hold the Pico 2's BOOTSEL button, plug it into a computer, and copy the file onto the drive that appears.

**Tested on an adapter.** On an ACE with the stock BIOS 2.2.0, on 2026-12-08 and 9, at 1 and 2 MHz, the first ACE SD Adapter was found at boot, and `FORMAT`, `SAVE`, `LOAD` and `DIR` worked on its built-in drive and on an SD card, every file reading back byte for byte ([Bench/LOG.md](../Bench/LOG.md)). The Storage Card Pro 1.1 in [AC6502-COB](https://github.com/AC6502/AC6502-COB) has the same circuit, and its SCP Controller is a copy of this firmware.

See [Firmware/ASDA Controller/README.md](ASDA%20Controller/README.md) for what it does, flashing it safely, its USB diagnostic port and building it.
