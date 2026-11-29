# The keyboards and joysticks

What the bench sessions of 2026-11-21 and 2026-11-22 found about the ACE's input, and what was changed for it. The
sessions are in [LOG.md](LOG.md). How the keyboard controller works now is in the
[AB Controller's README](../Firmware/AB%20Controller/README.md).

The ACE has two keyboards and two joysticks on the VIA's two ports. The AB Controller, an ATmega1284 at U6, drives a
key code onto PORT B for the keyboard matrix and onto PORT A for the PS/2 keyboard. The joysticks are wired straight to
the same port lines: joystick B (`J8`, `JOY(1)`) on PORT B and joystick A (`J6`, `JOY(2)`) on PORT A. To read a stick,
the BIOS tells the controller to let go of that port.

## BankedDemo's input (2026-11-21)

BankedDemo, the Flash Cart's demo, showed three faults on the ACE that the emulator didn't: the ACE keyboard did
nothing, one push of the stick stepped the gallery twice, and one key sent over serial stepped it twice. Each had its
own cause ([LOG.md](LOG.md#2026-11-21--bankeddemos-input)):

- **The keyboard: the controller restarted its sweep.** With nothing to do, BankedDemo read the stick back to back, so
  the controller let go of the port and took it back several thousand times a second. Each time it took the port back
  it started its matrix sweep from the first row, and a key needs two whole sweeps before it's sent, so no key ever
  was. Fixed in the firmware: an interrupted sweep now resumes where it stopped. A/B/A on the bench: dead with the old
  firmware, working with the fix, dead again with the old.
- **The stick: a bounce on the push.** The demo took the first reading of "released" as the end of the push, and a
  bounce gave it one with the stick still held. Fixed in the demo: it reads the stick once a frame and wants two
  frames alike.
- **Serial: the Return is a byte.** Every byte arrived once; `A` followed by Return is two bytes, and each stepped.
  Not a fault, and the demo still steps on CR and LF: a terminal sends one byte per key.

Either fix alone cured the keyboard; together, every key, push and byte stepped once.

## A held joystick and the matrix's key codes (2026-11-22)

A key typed on the ACE keyboard while joystick B held a direction arrived wrong: the stick's switch grounds its port
line, so the VIA read that bit of the key code as 0. Left is PB6, so `H` (`$48`) arrived as `$08`, and `C` with the
stick left arrived as `$03`, Ctrl-C, and stopped BASIC. Worse, between sweeps the controller drove PORT B high, so a
held direction shorted an ATmega output to ground through the switch for as long as it was held. There is no series
resistor on the line. PORT A has the same wiring for the PS/2 keyboard and joystick A.

The fix is in the controller's firmware, not the board:

- **Key codes are open-drain.** The controller never drives a port line high, so a held stick can't short an output.
- **A code is read back before it's sent.** If a stick holds a line the code needs high, the key waits until the
  stick lets go, rather than arriving wrong. A held key in the matrix counts as an explanation for a read-back that
  doesn't match, so typing with a key held still works.
- **The sticks are checked before each row of the sweep,** so a stick moved during a sweep doesn't make a key out of
  a column it pulled low.
- **The PS/2 keyboard rejects false clock edges.** The first fix let PORT B idle as pulled-up inputs, and with it the
  PS/2 keyboard lost about a third of its bytes, corrupted on arrival. Builds that changed one thing at a time traced
  it to the idle port: the PS/2 clock line picks up a false edge. The controller now ignores an edge when the clock
  is already high again, and checks each byte's start and stop bits.

With the final firmware: no stray keys with a stick moved in any direction, `:` (Shift and `;`) typed, Wizards Lab
and BankedDemo working with both keyboards and the stick, and every PS/2 byte received. A key whose code needs a line
the stick holds waits for the stick: that's the design, and the BASIC docs say so.

The COB's Keyboard Encoder Helper and the VCS's Input Board run the same firmware on their own ATmegas, with the same
fixes. Neither has been tried on its own machine yet.
