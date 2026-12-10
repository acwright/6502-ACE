> **Archived 2026-11-28.** SCOPEROM's record is now in AC6502-ACE `Bench/`: the session in `LOG.md` (2026-11-27), the legs' logs in `logs/2026-11-27-scoperom/`, the ROM and its watcher in `tools/scoperom/`, and what it found in `ALLIANCE-RAM.md`.
# SCOPEROM: the read fault on the scope, on the full machine, from a ROM of its own

**Status: the 2 MHz series ran on 2026-11-27 and is complete. The owner closed SCOPEROM for now after L8. The 1 MHz
series is for a later sitting, and the address-line question moves to `RAMRIG.md`.**

| Leg | Change | Result | J9 (bits) | Logs |
|---|---|---|---|---|
| L1 | as built | fail, 2 misses | D5 | `logs/scoperom-2026-11-27/L1` |
| L2 | the Hitachi in U7 | clean, 60 min | none | `L2` |
| L4 | the second Alliance (2625) in U7 | fail, 20 misses | D0, D5 | `L4` |
| L4b | L4 again, CH2 and CH3 on D0 | fail, 2 misses | D0 | `L4b` |
| L6 | the 74HCT00 in U14 | fail, 1 miss | D4 | `L6` |
| L8 | the second W65C02S in U1 | fail, 18 misses | D4, D5 | `L8` |

- **Not run:** the returns.
  - L3 was skipped by the owner, because the Hitachi's earlier record already had its A/B/A.
  - L5, L7 and L9 were skipped by the owner's rule: a return only after a clean change leg.
- **Four void starts are filed beside the legs:** L1's arming race, L6's misseated RAM, and L8's two flat-CH3
  starts.
- **Every probed miss read R1:** the wrong value comes out of the RAM while it drives the read, and both pins agree.
- **The timing table** is in `L4b/bench.md`.
- **Next:** `RAMRIG.md`, the Alliance RAM alone on an Arduino Mega: ruled 2026-11-28, firmware built and proven, the bench
  check next.

**The plan as ruled before the run (2026-11-27):** every decision closed; built and proven; ready to burn.
- **The ROM** (`scoperom/`) passes every check in the emulator at 2 and 1 MHz (`scoperom/PROOF.md`).
- **The watcher** passed simulated legs and a dry run against the Rigol.
- **The EEPROM, 2026-11-27:**
  - `scoperom.bin` burned with the TL866II+ onto an AT28C256 that held BIOS 1.x (owner: free to overwrite);
  - minipro's verify passed, and three read-backs matched SHA-256 `a301ae63…`.
- **The probes, checked under BIOS 2.2.0 (`scoperom/probecheck.py`, 2026-11-27):**
  - CH1 PHI2 at 500.0 ns, high 5.08–5.12 V;
  - CH2 and CH3 agree on all 1,195 cycles in five captures, with D5 high in about half;
  - CH4 PA0 steady high.

  CH2 and CH3 agreeing shows they share a toggling net; L1's first reference captures show it's D5.

The rulings are under *Rulings*.

This session puts a failing RAM read on the scope on the full ACE as built, with no cart. A new ROM in U8 runs one read
loop and signals every miss on one VIA port pin. It uses no BIOS code and no serial port, and nothing is uploaded.

**The run is autonomous:**
1. The owner sets up the probes once.
2. The owner powers on and leaves.
3. The agent's watcher drives the Rigol over Ethernet and saves every capture, raw and as screen images.
4. The watcher sounds a voice alert on the first miss, or when the agreed time passes with none.
5. The owner comes back, and the two evaluate together.

It stands apart from the other plans:
- **Test 3 of `logs/reviews/recommend-2026-11-27/RECOMMENDATIONS.md`** (0CFR, RAMSOAK 2's scope mode) stays as written.
- **`BUILDUP.md`** is closed (A24), and the frozen checker BU2 isn't used.
- **`RAMSOAK.md`** is a separate plan.
- **The BIOS 2.2.0 EEPROM** isn't changed. It comes out of U8 for this session and goes back afterwards.

## The goals

1. **Primary: capture the fault** on the full machine as built, with no cart: the failing bit at the CPU's pin and at
   the RAM's pin, around PHI2's fall, against good reads of the same instruction.
2. **Secondary: change one part at a time, capture again, and return to the as-built parts after each change**
   (A/B/A):
   - the Hitachi HM62256LP-70 in U7;
   - a second Alliance AS6C62256 in U7, never tried before;
   - the 74HCT00 in U14;
   - a second WDC W65C02S in U1.
3. **Later: the same series at 1 MHz,** only after the 2 MHz series is done.

**Why no cart (owner):** it may make misses more frequent, but it isn't needed for the fault, and the stock machine
doesn't have one.

## Rulings (owner, 2026-11-27)

- **Which loop:** build B, which copies the loop into RAM.
- **The clock:**
  - The first series runs at 2 MHz.
  - A 1 MHz series may follow, with the same legs, but only after the 2 MHz series.
- **The CPU swap:** an identical WDC W65C02S that the owner has on hand.
- **A second Alliance joins the series.** No second Alliance has been tried before.
- **EEPROMs:** spare AT28C256s are plentiful.
- **Probe moves:** as few as possible, ideally none.
  - The probes are set up once.
  - The machine is powered on and left to run.
  - A miss sounds a voice alert, and so does the agreed time limit passing with no miss.
  - The owner comes back, and the evaluation is done together.
- **Every leg ends at 60 minutes, misses or not** (owner, after L4b). Reaching 20 misses can end it sooner. Before
  this, the limit sounded only for a leg with no miss, and L4b ran 69 minutes until the owner ended it.
- **Every scope image is captured and saved.**

## What the record says about this machine without the cart

- **`romreads` failed on this exact machine with no cart, at 2 MHz, as built.** This was SCOPE.md results 4–6
  (2026-11-23): BIOS 2.2.0, every IO on, the CF card in, the ACE's own supply at 5.15–5.16 V, 2,048 passes (about
  5 minutes) each.
  - 45 failures with U14 the 74HC00 `54AG5VM G4`.
  - 14 with the 74HC00 `63ANVHK E4`.
  - 4 with the 74HCT00 `18ANHYM G4`.

  U7 was the Alliance 2303, with pin 22 bent out and wired to U14 pin 8 (`RB`). Probes were clipped on during those
  runs.
- **BU2 on the same machine with no cart (step −1, 2026-11-24 14:52) was clean in both runs.** By A21 that means only
  "not seen".
- **The base with the Alliance alone (0X) failed once in four runs** (2026-11-26 14:20, a STACK sum).
- **The Hitachi has never failed:**
  - clean in 6 of 6 runs where the Alliance failed every run (A21);
  - clean in both −1H steps, with the cart.
- **At 1 MHz,** failures are on record only with the cart (2026-11-21).
- **Every program that showed the fault ran its test loop from RAM.** `romreads`, step4d and BU2 were all loaded over
  serial and run from RAM. Build B does the same.
- **Those programs ran with interrupts on.** BASIC's `SYS` and the loader both `cli` (SCOPE.md, *The tools, audited*),
  and the BIOS had both keyboard encoders enabled.

  This ROM does neither: interrupts stay off and the encoders stay off. L1, the first leg, shows whether the fault
  still appears.

## The machine

**As built, owner to confirm before the first power-on:**
- **The board and parts:**
  - ACE Board Rev 1.0 with the RAM Patch 1.1;
  - U7 the Alliance AS6C62256 2303, pin 22 in its socket (on `RB`);
  - U14 the 74HC00 `54AG5VM G4`, the build-up's fixed U14;
  - U1 the W65C02S that has been in it throughout.
- **Every IO position on SW69 closed.** IO6 (position 6) must be closed, since the scope pin comes from the VIA. The
  serial port's position (IO5) may be open or closed, because the ROM never touches the ACIA. Record which.
- **J1 at 2 MHz** for the first series.
- **The ACE's own supply,** VCC read at TP1–TP2 after power-on and again at the evaluation.
- **The CF adapter and card in, and the VGA cable in,** as in step −1. No cart in J17.

**Changed for this session:**
- **U8 holds the scope ROM** (build B) in place of the BIOS 2.2.0 EEPROM. The BIOS chip is labelled and set aside,
  untouched.

**Out for this session, because they share the VIA's port lines:**
- Both joysticks (J6, J8), since a held stick grounds a line the VIA drives.
- Anything on J22 (the keyboard matrix header).
- The PS/2 keyboard. It would do no harm with its encoder off, but it's simpler out.

Nobody presses the on-board keys during a leg: a key joins a port A line to a port B line.

**The serial cable** may stay in J12 or come out; record which. Nothing opens the port.

**Record each part with its date code or lot,** including the second Alliance and the second W65C02S.

## The ROM

### What it does

At reset the ROM:
1. disables interrupts;
2. sets the stack;
3. sets PA0 and all of port B as outputs, high: the values first, then the directions;
4. writes `$00` to `$3B`, the pointer's low byte;
5. copies the loop to `$0200` and jumps there (build B).

The loop takes each page from `$C0` to `$FE` in turn:
- It writes the page number to `$3C`.
- It reads every byte of that page with `lda ($3B),y`.
- It compares each value with the page number, read from an identity table in ROM.

The pointer address and the instruction are `romreads`'s and BU2 ROMREADS's own. In the ROM, every byte of page
`$PP` holds `$PP`. So a pointer byte read wrong sends the read to another page, and the value that comes back is that
page's number. XORed with the right page, it names the bits that read wrong.

Once a pass, the first read of page `$C0` is a **reference read**. It goes through the same handler as a miss, so the
scope pin falls at the same cycle after it. A pass takes 258,768 cycles, so the reference pulse is also a heartbeat:
129.4 ms at 2 MHz (7.73 Hz), and 258.8 ms at 1 MHz (3.86 Hz). The emulator proof measured it.

### The read under test, cycle by cycle

| Cycle | Instruction | On the bus |
|---|---|---|
| 1–2 | `lda ($3B),y`: opcode `$B1`, operand `$3B` | the loop's code, in RAM at `$02xx` |
| 3 | | RAM `$003B`: the pointer's low byte, `$00` |
| **4** | | **RAM `$003C`: the page byte, the read under test** |
| 5 | | ROM `$PPyy`: the fill byte `$PP`. The RAM is deselected (A15 high) |
| 6–9 | `cmp Ident,x` | code, then ROM `$BF00+x`, which holds x |
| 10–11 | `bne Strobe`, not taken | then `iny` and `bne`: the next page-byte read comes 16 cycles (8 µs) later |
| 10–12 | `bne Strobe` taken (a miss), or `bra Strobe` (the reference read) | |
| 13–16 | `stz $9401` | **PA0 falls on cycle 16's write: 12 cycles after the page-byte read** (6.0 µs at 2 MHz, 12 µs at 1 MHz) |
| then | `eor Ident,x` and what follows | the bits that read wrong; the pulse's length and J9's record |

Cycles 3–5 match `romreads` and BU2 ROMREADS: `$00` from RAM, the page byte from RAM, then a ROM read. Nothing after
PA0's fall changes when it falls.

No instruction crosses a page, so no cycle count changes. The emulator proof checks the offset, and each capture
checks it again on the board.

### The signals

**PA0, J10 pin 4: the scope pin.** Every event pulls it low, and the length of the low pulse says which event:

| Event | PA0 low for (PROOF.md) | At 2 MHz | At 1 MHz | Falls |
|---|---|---|---|---|
| A good reference read: the heartbeat | 15 cycles | 7.5 µs | 15 µs | 12 cycles after the reference read's page byte |
| A miss on other bits only | 51 cycles | 25.5 µs | 51 µs | 12 cycles after the failing page byte |
| A miss on the probed bit (D5 in this build) | 99 cycles | 49.5 µs | 99 µs | 12 cycles after the failing page byte |
| An NMI. Nothing on this machine should cause one | 207 cycles | 103.5 µs | 207 µs | whenever it comes |
| A BRK or an IRQ. Interrupts are off, so either is a crash | held low; the CPU stops (`STP`) | | | the heartbeat stops |

The watcher's thresholds sit halfway between neighbouring lengths: 33, 75 and 153 cycles.

**PB0–PB7, J9: the record.** Each pin stays low once its bit has read wrong since power-on, so a DMM on J9 at the
evaluation shows every bit that failed. The ROM keeps this record in the VIA's own output register, not in RAM.

| Bit | J9 pin |
|---|---|
| D0, D1, D2, D3 | 4, 6, 8, 10 |
| D4, D5, D6, D7 | 9, 7, 5, 3 |

**The headers:** J9 carries PB0–PB7, CB1 and CB2; J10 carries PA0–PA7, CA1 and CA2. Each has VCC on pin 1 and GND on
pin 2 (ACE Rev 1.0 netlist).

**The pull-ups:** each port line has a 1k pull-up to VCC (R7–R14, R16–R23). So a pin the ROM holds low sinks about
5 mA: PA0 only for its pulses, and a J9 pin from its bit's first miss until power-off.

**PA1–PA7 stay inputs.**

### What it leaves alone

**The ATmega keyboard controller (U6) never drives the ports during this session.** It enables an encoder only while
the VIA holds CA2 or CB2 low (AB Controller `serviceEncoderEnables()`). Its own pins have pull-ups (`INPUT_PULLUP`). The
VIA's reset leaves CA2 and CB2 as inputs, and the ROM never writes the PCR. Both encoders therefore stay off, and U6
leaves every port line as a pulled-up input. The BIOS, by contrast, enables both.

**Also never touched:**
- the ACIA (U4);
- the RTC (U18);
- the CF card;
- the SID (U9);
- the PICO9918 PRO (U3), so the screen shows whatever the card shows at power-on;
- the banked RAM and its latches.

**Everything the ROM does touch:**
- `$3B` and `$3C`;
- the stack page, only in the NMI handler;
- the loop's copy at `$0200`;
- the VIA's ORA, ORB, DDRA and DDRB.

### The image

**A 32 KB image for an AT28C256 in U8,** laid out as `BIOS.cfg` lays out the BIOS. The CPU sees U8 at `$A000`–`$FFFF`.

| Range | Holds |
|---|---|
| `$8000`–`$9FFF` | `$FF`: under the IO selects, never read |
| `$A000`–`$A1FF` | reset, the loop's master copy, the NMI and crash handlers |
| `$A200`–`$BEFF` | `$FF` |
| `$BF00`–`$BFFF` | the identity table: the byte at `$BFxx` is `$xx` |
| `$C000`–`$FEFF` | every byte of page `$PP` is `$PP` |
| `$FF00`–`$FFF9` | `$FF` |
| `$FFFA`–`$FFFF` | the NMI, RESET and IRQ vectors |

A pointer byte read with a 0 as 1 can only move up, from `$C0`–`$FE` to `$C1`–`$FF`, so the decode stays clean. There
are two exceptions:
- A read landing on `$FFFA`–`$FFFF` returns a vector byte. It still counts as a miss, but its bits don't decode.
- A 1 read as 0 can move down, into the code or into IO. That shape has been seen once at most (`$FD` as `$FC`, which
  could also be A8). Such a read still counts as a miss.

**Blind spots:**
- A wrong low byte (`$3B`) stays on the same page and reads the same value, so this loop can't see it.
- A wrong ROM byte and a wrong pointer byte give the same XOR. Only the scope tells them apart.

**The probed bit is a constant in the build:** D5, the bit seen most. A build for another bit is a new EEPROM, and its
bus probes move to that bit's pins.

### The proof before burning (agent)

`buildup/scoperom/build.sh` assembles build B with ca65 and ld65, the BIOS's toolchain. It also builds a fake image for
the emulator only:
- **The fake image** is build B with two fill bytes changed:
  - `$D780` holds `$F7`, a D5 flip, which is the probed bit;
  - `$E340` holds `$F3`, a D4 flip, which is another bit.
- The faults come from the data, not the code, so the timing stays exact.
- It's named and hashed as fake, and never burned.

`imagecheck.mjs` checks every byte of the burnable image against the table above. `prove.mjs` runs both images headless
in AC6502-EMULATOR at 2 MHz and at 1 MHz (the `ramsoak/emu.mjs` harness, through the JSON-RPC debug protocol):
- **The burnable image:**
  - In at least 50 passes, every pulse is a reference pulse, and each pass has exactly one.
  - The pass length and each pulse's length in cycles are recorded.
  - J9 stays all high.
- **The fake image:**
  - Each pass gives one probed-bit pulse at `$D7`/Y `$80` and one other-bit pulse at `$E3`/Y `$40`.
  - PA0's write comes 12 cycles after each page-byte read, for misses and references alike.
  - J9's PB5 and PB4 go low and stay low.
- **Every run:** no BRK, no IRQ, and no write outside the addresses listed in *What it leaves alone*.

The hashes go in `SHA256SUMS`. The emulator counts the W65C02S's cycles; the board's own traces check them (RAMSOAK
`NOTES.md` item 37 makes the same caveat).

### Burning (owner)

**Burn build B onto a spare AT28C256 with the TL866II+** (`minipro -p AT28C256`). The BIOS 2.2.0 chip isn't put in the
programmer.

**Verify by reading it back three times;** all three must match the image's SHA-256. The ZIF has misread before (see
bench programmers), so a read that doesn't match is retried, never trusted. Label the chip with the build and its hash.

## The scope: one setup for every leg

| Channel | Probe | Ground |
|---|---|---|
| CH1 | PHI2 at U1 pin 37, the CPU's own pin (never probed before) | U1 pin 21 |
| CH2 | D5 at U1 pin 28 | U1 pin 21 |
| CH3 | D5 at U7 pin 17 | U7 pin 14 |
| CH4 | PA0 at J10 pin 4, the scope pin | J10 pin 2 |

**The probes:** the scope's own 10x probes, with their 15 cm ground clips. Edges and same-probe A/B comparisons are
trusted; the ringing for about 30 ns after an edge is not (SCOPE.md, *Equipment*).

**When a probe comes off:** only when its chip is changed.
- The U7 legs re-clip CH3 on the same pins.
- The U1 legs re-clip CH1 and CH2.
- The U14 legs move nothing.
- CH4 never moves.

**The agent sets every scope setting** over SCPI and records them in every capture's file:
- 250 MS/s on four channels.
- A fixed memory depth.
- A window of about 90 µs before the trigger and 20 µs after it. That holds the longest pulse, the page-byte read 12
  cycles before PA0's fall, and the good reads of the same byte at 16-cycle steps before that.

**Two trigger modes**, both pulse-width triggers on CH4, set by SCPI and never by moving a probe:
- **Miss mode:** a low pulse longer than the reference pulse, which catches every miss and NMI.
- **Reference mode:** a low pulse of the reference pulse's length.

The point where a pulse trigger fires is read off the first captures, and the window allows for it either way.

## The watcher

`buildup/scoperom/watch.py`, built from `scope/tools/rigol.py`, `raw.py` and `grab.py`, runs one leg unattended. It
drives the Rigol at `192.168.0.168:5555`, and `alert.sh` speaks its alerts. The agent starts it in the background
before the owner powers on:

`python3 watch.py L1 --freq 2 --parts "<the parts in U1, U7 and U14, with their lots>"`

The defaults are the approved decisions: a 60-minute limit, references every 5 minutes, 10 at each end, and 20 misses.

**1. Set up and wait.** It sets up the scope and records the settings. Then it waits in reference mode for the
heartbeat. With none within 5 minutes of starting, it sounds the alert: *"No heartbeat on leg L1."*

**2. Take the first references.** Once the heartbeat is seen, it takes 10 reference captures, then switches to miss
mode.

**3. Watch for misses.**
- **Every trigger** is saved and classed by its pulse length: probed bit, other bits, or NMI.
- **The first miss** starts the alert: *"A miss on leg L1."* It repeats every 30 seconds until the owner acknowledges,
  for at most 8 hours, as `donealert.sh` did.
- **After the first miss** the watcher keeps capturing until it has 20 misses, the time limit passes, or the owner
  acknowledges. A later miss doesn't sound the alert again, so the agent can silence it and let the captures go on.
- **The 20th miss** ends the capturing and sounds the alert again, even if it was silenced: *"20 misses on leg L5. The
  leg can end."*

**4. Check the heartbeat.** Every 5 minutes it switches to reference mode for one capture, then back.
- Each of these captures adds to the reference set and checks the heartbeat.
- If no reference pulse comes within 5 seconds, it sounds the alert: *"The ROM stopped on leg L1."* That covers a crash,
  a reset or a lost supply.
- Misses that come in those few seconds aren't captured, but J9 still records them.

**5. The time limit** (decision 1) ends every leg, misses or not (owner, after L4b). It stops capturing misses, keeps
the heartbeat checks, and sounds the alert, even if an earlier one was silenced: *"No miss on leg L1 in 60 minutes."*,
or *"Leg L5 has run 60 minutes, with 2 misses. The leg can end."* J9 goes on recording misses until the evaluation.

**6. On acknowledgement** (the owner tells the agent, and the agent creates the file `ACK` in the leg's folder), it:
- stops the alert;
- takes 10 more reference captures;
- writes the leg's summary;
- exits.

**Every capture saves:**
- **The raw data:** every channel's raw trace and preamble, the settings, the trigger mode, the time, and the pulse's
  measured length and class.
- **The screen, twice:**
  - a screenshot of the whole window;
  - a zoomed screenshot (the scope's delayed timebase) centred on the page-byte read's PHI2 fall, found from the raw
    data.
- **A plot drawn from the raw data,** with the page-byte read, PHI2's fall and the 1.4 V and 2.5 V levels marked.

**Where:** each leg's files go in `buildup/logs/scoperom-<date>/<leg>/`. `summary.md` has:
- the trigger times and classes;
- VCC as the owner read it;
- the parts and their lots;
- the ROM's hash;
- the scope settings.

**Each capture takes about 8 seconds** to read and save, the screenshots included; nothing is captured meanwhile. The
zoom needs about 4 seconds of that: the scope ignores a zoom scale sent at once, and its "Can Operate Now!" note has to
clear before the screenshot.

**Proof before the first leg:**
- **In simulation (`--sim`), done 2026-11-27:**
  - a leg with misses, references and acknowledgement;
  - a leg at 1 MHz with no misses and a heartbeat that dies.

  Each pulse class, the placing of the page-byte read 12 PHI2 falls before PA0's fall, the earlier reads, the
  time-limit and stopped-ROM alerts, and the summary came out as designed.
- **Against the Rigol (`--dry`), done 2026-11-27,** with nothing to trigger on:
  - every setting read back;
  - a forced capture saved 30,000 points a channel at 250 MS/s, from −90 µs to +30 µs;
  - both screenshots saved, the zoom at 20 ns/div.

  The dry run found two things, both fixed: memory depth takes only while the scope runs, and the zoom needs a pause.
- **On the board, still to do:** L1's first reference captures check the 12-cycle offset against PHI2 on CH1, and
  where the pulse trigger fires.

## The legs

| Leg | U7 | U14 | U1 | What it answers |
|---|---|---|---|---|
| L1 | Alliance 2303 | 74HC00 `54AG5VM G4` | the first W65C02S | the primary goal |
| L2 | Hitachi HM62256LP-70 | as built | as built | change 1 |
| L3 | as built | as built | as built | the return. **Skipped** (owner, 2026-11-27, after L2's clean): the Hitachi's earlier record already has its A/B/A |
| L4 | the second Alliance AS6C62256 | as built | as built | change 2: does another Alliance fail, and on which bits? |
| L4b | the second Alliance, as in L4 | as built | as built | added at L4's evaluation: L4 again with CH2 and CH3 moved to D0 (U1 pin 33, U7 pin 11), since 19 of L4's 20 misses were on D0 |
| L5 | as built | as built | as built | the return. **Skipped** (owner, 2026-11-27): L4 failed, so a return had nothing to confirm |
| L6 | as built | 74HCT00 `18ANHYM G4` | as built | change 3 |
| L7 | as built | as built | as built | the return. **Skipped** (owner, 2026-11-27): L6 failed, and its D4 bit is already on record for the 2303 |
| L8 | as built | as built | the second W65C02S | change 4 |
| L9 | as built | as built | as built | the return. **Not run:** L8 failed, so a return had nothing to confirm |

**Each leg, in order:**
1. **Power off.** Make the leg's change. Inspect U7 pin 22 whenever U7 is moved, and re-clip any probe whose chip
   changed.
2. **Owner:** tell the agent "ready".
3. **Agent:** start the watcher.
4. **Power on.** Every leg starts by power-on (A22).
5. **Owner:** read VCC at TP1–TP2, then leave the bench. Nothing is touched until the alert.
6. **The watcher runs the leg** until an alert.
7. **At the alert, the owner:**
   - reads VCC at TP1–TP2;
   - reads J9's pins with a DMM (high or low);
   - acknowledges.
8. **The evaluation,** together, before the next leg:
   - what was captured;
   - the readings below;
   - whether to go on or change the plan.

**Time:** an as-built leg should alert within minutes, since SCOPE result 4 saw 45 misses in about 5 minutes. A change
that stops the fault runs to the time limit. With 60 minutes, the series is about 6–8 hours with evaluations. Legs can
be split across sittings, as long as each sitting opens with an as-built leg.

**The 1 MHz series:**
- **When:** after L9, with the same legs.
- **The change:** J1 moved with the power off; the probes don't move.
- **The time limit:** set then. No failure without the cart is on record at 1 MHz.

## The readings, fixed before the first leg

**Each leg is clean or fail.**
- **A fail** is at least one miss captured, or a J9 pin low at the evaluation.
- **A clean leg** means only "not seen in that leg" (A21).
- **Counts** are recorded, never compared across a change.

**Each probed-bit capture** is compared with the good reads in its own window and with the leg's reference captures:
- **R1. The RAM drives a 1.** At U7's pin, D5 is high while U7 drives the page byte (cycle 4, PHI2 high, before its
  fall). It's high at U1's pin too. On good reads it's low there. The wrong value comes out of the RAM chip.
- **R2. The line rises after the RAM lets go.** D5 is low while U7 drives, as on good reads. It rises only after PHI2
  falls, and crosses the CPU's threshold before the CPU's hold time ends. Something pushes the line after the release.
  Finding which edge means a probe move, for the evaluation to decide: U7 pin 22 (`RB`) or pin 20 (`/CE`, A15).
- **R3. The two pins disagree.** At PHI2's fall, D5 at U7 differs from D5 at U1. The cause lies between them, or at
  the CPU's input.
- **R4. No difference.** At 4 ns a sample, failing reads look like good ones. The next step is two channels at
  500 MS/s, the scope pin and D5 at U1.
- **R5. The probes may stop it.** An as-built leg that should fail runs to the time limit clean. The evaluation may then
  run the leg again with CH1–CH3 off the bus. That is the probes' A/B, and the only probe change this plan foresees.

**Across the changes:**
- **S1, clean or fail:** each leg's result, read as above.
- **S2, the good reads:** on reference captures, D5 at U7 and at U1 from PHI2's fall to 40 ns after:
  - its highest level above the settled low;
  - when it crosses 1.4 V, if it does.

  A change's difference is reported only when it is larger than the difference between the two as-built legs either
  side of it, under the same probes.
- **S3, the failing captures in a change's leg:** read as R1–R4.
- **S4, the bits:** J9's record per leg. Whether the failing bits follow the RAM chip (L1 against L4) is read from J9
  and the captures.

## Rules carried over

These come from `BUILDUP.md` and the owner's standing rules:
- **Changes:**
  - power off for every change;
  - nothing touched during a leg;
  - A/B/A for every change.
- **Reading results:**
  - clean or fail only;
  - a clean run means "not seen in that run" (A21);
  - no time-of-day, warmth, power-cycling or handling explanations;
  - a pre-registered test before any hidden-variable claim.
- **VCC:** the reading after power-on and the reading at the evaluation within 0.05 V, or the leg is run again.
- **Disabling a part:** done with an SW69 position, never by pulling it.

## Risks

- **The loop differs from the ones that failed.** Interrupts are off and the encoders are off. L1 answers this: if it
  runs to the time limit clean, that is the first thing to report and evaluate.
- **The probes' load on D5** may stop the fault (R5).
- **The watcher's dead time:** a miss during a save or a heartbeat check isn't captured. J9 records its bit, and the
  first-miss alert doesn't depend on catching every miss.
- **The pulse trigger's firing point** isn't known in advance. The window allows for both ends of the pulse, and L1's
  first captures settle it.
- **A held joystick or a pressed key** fights a driven port line. Joysticks are out, and nobody presses keys.
- **The long ground clips:** edges and same-probe A/B comparisons only.
- **The programmer's ZIF:** three matching reads, never one.

## Decisions (approved by the owner as recommended, 2026-11-27)

1. **The time limit per leg at 2 MHz.** Recommended: 60 minutes. That is well past an as-built leg's expected first
   miss, and long enough that a clean Hitachi or 74HCT00 leg means something. **After L4b the owner made it the end of
   every leg, misses or not;** 20 misses can end a leg sooner.
2. **The heartbeat and reference cadence.** Recommended: one reference capture every 5 minutes, plus 10 at the start
   and 10 at the end of each leg.
3. **Misses captured per leg.** Recommended: up to 20 after the alert starts, so the evaluation has a set to read.

## What this plan read

- **ACE Board Rev 1.0 netlist** (`Production/ACE Board/Rev 1.0/netlist.ipc`):
  - J9 and J10;
  - the port lines' other loads (U6, J6, J8, J22 and the on-board key switches) and their 1k pull-ups;
  - U1, U7 and U8's pins;
  - SW69's positions.
- **ACE `BOM.md`:** U8 is an AT28C256-15PU; the pull-ups are 1k.
- **AB Controller `src/main.cpp`:**
  - the port idle state;
  - `serviceEncoderEnables()`;
  - CA2 and CB2 as `INPUT_PULLUP`;
  - NMIB released.
- **AC6502-BIOS:**
  - `BIOS.inc`: the IO map, and the VIA at `$9400`–`$940F`;
  - `BIOS.cfg`: the image layout;
  - `Kernal.asm` `Reset` and `InitKBImpl`: the BIOS enables both encoders.
- **`scope/SCOPE.md`:** *Equipment*, *Signals*, results 4–6 and 13, and *The tools, audited*.
- **`scope/tools/`:** `rigol.py`, `raw.py`, `grab.py` and `rbcap.py`.
- **`archive/p11/cart-reads/romreads.asm`:** the loop, the pointer at `$3B`/`$3C`, and that it runs from RAM.
- **`STEPS.md`:** step −1, −1C, −1H and 0X.
- **`RAMSOAK.md`, and `ramsoak/` (`ramsoak.cfg`, `emu.mjs`):** the image layout and the emulator harness.
- **`logs/reviews/recommend-2026-11-27/RECOMMENDATIONS.md`,** test 3: readings R1–R5, adapted here.
