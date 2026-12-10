# Checking the ACE

Two scripts check the ACE's banked RAM: one the logic as drawn, one a built board. Run them from the repository's
top folder.

## Checking the schematics
`check-schematics.mjs`

The banked RAM's latch enables were wrong in Rev 1.0, and wrong again in a different way in the first RAM Patch, and both times the gates looked right on paper. This script checks the logic instead of reading it. It asks KiCad for each board's netlist, builds the glue logic from the gates it finds there, and drives every address, as a read and as a write, with PHI2 high and low and with a cartridge in and out. That is 524,288 bus states per board. For each one it compares every chip select, read and write strobe, and bank latch enable against the memory map, and checks that exactly one chip drives the data bus on a read and exactly one takes a write. A net that nothing drives counts as a failure, so a missing wire fails too.

It checks two boards: Rev 1.1, and Rev 1.0 with the ACE RAM Patch Rev 1.1 fitted. The patch's headers name the sockets they plug into (`74HC00 (U12)`), and the script pulls those chips and joins each header pin to its socket's net. For Rev 1.1 it also checks that the CPU, VIA, ACIA and SID all run from U5's 1 MHz output, that the video card's `/INT` reaches `IRQB` only through a diode, and that `RESB` has a pull-up.

Run it after any change to either schematic:

```sh
node Tests/check-schematics.mjs
```

It needs Node.js and KiCad's `kicad-cli`, which it finds on the `PATH`, at the macOS default location, or through a `KICAD_CLI` environment variable. It takes about 15 seconds, prints `ok` or `FAIL` for each check with example bus states for any failure, and exits non-zero on a failure.

## Checking the banked RAM
`check-ram.mjs`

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

`Tests/check-ram-fault.cjs` shows that the test can fail. It runs the program on the [emulator](https://github.com/AC6502/AC6502-EMULATOR) with a fault added to the emulated RAM card: the first RAM Patch's decode, a stuck latch bit, or a latch that never loads. Each fault has to produce failures. The file's header has the command.
