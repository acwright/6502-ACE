# Bench

The ACE's bench record: every bench session on the ACE, what it ran on, what it found, and the tools that ran it.

- **[LOG.md](LOG.md):** the running log, newest first, one entry per session, from 2026-11-03.
- **[2MHZ.md](2MHZ.md):** what the sessions of 2026-11-09 to 2026-11-12 found about running at 2 MHz.
- **[ALLIANCE-RAM.md](ALLIANCE-RAM.md):** what the sessions of 2026-11-21 to 2026-12-09 found about the Alliance RAM's
  read fault, and the paper review of 2026-12-12, with its explanation and the tests that would confirm it.
- **[INPUT.md](INPUT.md):** what the sessions of 2026-11-21 and 22 found about the keyboards and joysticks.
- **`logs/<date>-<label>/`:** each session's raw logs and summaries, as the tools wrote them.
- **`tools/`:** the tools those sessions used, as source.

## What a log entry holds

The date; the machine and its boards, with their revisions; the parts that matter (chip, maker, date code or lot);
the jumpers and switches; the clock; the ROM; the program; the result; the log folder; and a one-line conclusion. A
session that used a board from another AC6502 repository names it, with its revision and repository, and that
repository's `Bench/LOG.md` gets a one-line pointer back here.

The bench tools in forge's `bench/` write this log themselves: each run of `run.mjs`, `daemon.mjs`, `soak.mjs` or
`loadloop.mjs` needs a session and its setup, saves its raw text and summary in the session's `logs/<date>-<label>/`,
and rewrites the session's entry at the top of `LOG.md` ([forge's `bench/README.md`](https://github.com/AC6502/AC6502-FORGE/blob/main/bench/README.md)). A
session run with other tools, such as the scope's below, adds its entry and folder by hand, in the same form.

## The folders

| Folder | What it holds |
|---|---|
| `logs/2026-11-03-ram-patch/` | The ACE RAM Patch Rev 1.1's test: `check-ram.mjs`'s output, with fewer cards and with every card |
| `logs/2026-11-09-flash-cart/` | The Flash Cart's first runs on the ACE: the bank test's and the read tests' serial captures, the expected sums and the emulator's run |
| `logs/2026-11-09-cart-reads/` | The 1 MB cart's read tests, steps 1 to 6: each run's `.txt` and `.json`, and the runner's console |
| `logs/2026-11-10-cart-bisection/` | The cart's reads from power-on, with no cart at 2 MHz, cold and tapped; the runners' console in `console/` |
| `logs/2026-11-10-2mhz/` | The read fault at 2 MHz: every `romreads` run, the RAM and U14 swaps and the soak (`soak-ACE-*.summary`), the console in `console/`, and an emulator check in `emulator/` |
| `logs/2026-11-11-1mhz/` | The carts at 1 MHz with the 74HCT00, the other writes (`check-ram`, `hctwrites`), the R65C51P2 and the cleaned cart |
| `logs/2026-11-12-bios/` | BIOS 2.1.0's round: `boots.jsonl` (every boot), `rt.jsonl` (the CF round trip), `joy.jsonl` (the keyboards and `JOY()`) |
| `logs/2026-11-21-bankeddemo-input/` | BankedDemo's input: the session's serial log, and a dry run against the emulator in `dry-run/` |
| `logs/2026-11-21-cart-reads/` | The 1 MB cart's reads with the RAM, the CF card and the ARMSID in and out, and the one-wire fix |
| `logs/2026-11-22-joystick-ports/` | The keyboard controller's fuse reads after every write (`fuses/`) |
| `logs/2026-11-22-soak/` | The three-hour soak of the one-wire fix: `SOAK.md`, every job's text and summary, `serial.raw`, and a void start |
| `logs/2026-11-23-soak/` | The one-wire fix at 2 MHz, the supply voltage and `bankreads`: one folder a soak, voids included |
| `logs/2026-11-23-scope/` | SCOPE, 2026-11-23: PHI2-to-`RB` delays and the RAM's `/OE`, as numbers, and the `romreads` and `busmargin` run logs |
| `logs/2026-11-24-scope-rb/` | SCOPE, 2026-11-24: the traces of `RB` against PHI2, for both 74HC00 lots |
| `logs/2026-11-24-buildup/` | The build-up, all three sittings and the VCC sweep: one folder a run (`raw.txt`, `summary.json`, `progress.json`), one `close-step…json` a step, `STEPS.md` (the table `bu.mjs close` writes), the cart's read logs in `cart-verify/`, and the runner's last output (`.runsay-last.txt`). They share one folder because `bu.mjs` reads them together |
| `logs/2026-11-27-scoperom/` | SCOPEROM: one folder a leg, L1 to L8, with the void starts beside them, and the probe check before L1 (`probecheck/`) |
| `logs/2026-11-28-ramrig/` | The RAM rig: `wiring/`, the bench check (`BC/`, `BCi/`), `T1/`, `BRK/`, and the session's own scripts (`tools/`), which its notes cite as `../tools/` |
| `tools/scoperom/` | The scope ROM and its watcher |
| `tools/scope/` | The Rigol's SCPI library, and SCOPE's scripts |
| `tools/ramrig/` | The RAM rig's firmware generator, its proof and its logger |
| `tools/ramsoak/` | A soak ROM for U8, built and proven in the emulator, never burned |
| `tools/checker/`, `tools/bu.mjs` | The build-up's checker, BU2, and its host tool |
| `tools/review/` | The paper review of 2026-12-12: `pages.py` counts every `romreads` and build-up run's misses by byte value, from the logs here and, with AC6502-KIM beside this repository, the KIM's |
| `tools/bios-2.1/` | BIOS 2.1.0's round (2026-11-12): `boot.mjs` (a boot's `HW_PRESENT` and CF poll count), `rt.mjs` (the CF round trip), `joy.mjs` (`JOY()` with a keyboard busy), `raw.mjs`, `listen.mjs` |
| `tools/bankeddemo-input/` | BankedDemo's input (2026-11-21): `p15.mjs`, the session's serial tool, `emucheck.mjs`, its check in the emulator, `hex2bin.py`, and the firmware and demo fixes as patches |
| `tools/abcontroller-diag/` | The keyboard controller with PS/2 counters added (2026-11-22): one folder a build, `diag` (G1d), `diag-f1` (F1d), `diag-v1` to `diag-v5` and `diag-g2`, each `main.cpp`, `platformio.ini` and `fuses.cfg` |

A leg's or run's folder holds its notes (`bench.md`, written at the bench), the watcher's `summary.md`, `watch.log`,
`events.csv` and `settings.json`, and the rig's `riglog.log`. `ACK` is the empty file that ended a leg.

## What isn't here, and where it is

**The write-ups are here,** in [`writeups/`](writeups/README.md): the plans the tools' comments name (SCOPEROM.md,
RAMRIG.md, BUILDUP.md, RAMSOAK.md), the reviews, SCOPE's write-up, and the earlier sessions' notes (STABILITY,
CART-READS, the soaks, P15, P17, the BIOS plan), copied unchanged on 2026-11-29.

Only plain text goes in git. The bulk captures, images and builds are kept off the repository, on the owner's Mac, in
a bench archive. From the sessions of 2026-11-09 to 2026-11-22, the archive holds these:

- **CF card images and backups:** `p11/cart-reads/cfcard/` (248 MB), among them the two backups the faulty USB reader
  damaged, which must not be restored.
- **Builds:** `p11/cart-reads/build/`, the programs and cart images as built then, and the BIOS images they were
  checked against. forge's `bench/` rebuilds every one byte for byte.
- **The runner's queue:** `p11/cart-reads/queue/`, the jobs `daemon.mjs` took, ran and finished.
- **Chip reads and firmware images:** the keyboard controller's flash and EEPROM reads and every firmware build tried
  (`p15/p15/`, `p17/p17/`), and the carts' images (`p15/p15/carts/`, `p17/p17/carts/`, and the bank test's `.crt`s in
  `flash-cart-bringup-2026-11-09/banktest/`).
- **The diagnostic firmware's builds:** the `.pio/` folders of `p17/p17/diag*/`. Their sources are in
  `tools/abcontroller-diag/`.

From the sessions of 2026-11-23 to 2026-11-28, the archive's `ram-fault/` folder holds these, beside the plans the
tools were written for:

- **Scope captures:** every leg's and run's `captures/` folder (the scope's raw traces, two screenshots and a plot a
  capture), in `buildup/logs/scoperom-2026-11-27/` and `buildup/logs/ramrig-2026-11-28/`; the rig's `BC/diag/` and
  `probecheck/` screenshots; SCOPE's screenshots in `scope/data/`.
- **ROM, cart and EEPROM images:** `buildup/scoperom/scoperom.bin` and `scoperom-fake.bin`; `buildup/ramsoak/*.bin`;
  the cart and EEPROM read-backs in `buildup/logs/cart-verify/`, `cart512-verify/` and `u8-verify/`, and
  `buildup/scoperom/build/readback/`.
- **Builds:** the frozen BU2 build in `buildup/checker/build/` (the programs, the BIOS 2.2.0 and cart images it was
  checked against, the oracle, the proof, `FROZEN.json` and a copy of every frozen file); `buildup/ramrig/build/`;
  `buildup/ramsoak/build/` and `proof/`; `buildup/scoperom/build/`.

`Bench/.gitignore` keeps builds, images and captures made here out of git.

## The tools

They were written on the bench machine and need, between them: Python 3, Node 22 or later, cc65 (`ca65`, `ld65`), a
built AC6502-EMULATOR checkout (`npm run build:cli`) for the emulator proofs, named by `EMULATOR_DIR` (or each
tool's own `SCOPEROM_EMULATOR`, `RAMSOAK_EMULATOR` or `RAMRIG_EMULATOR`), PlatformIO's AVR toolchain under
`~/.platformio` for the rig, and the Rigol DS1054Z on the network (SCPI on port 5555). Their comments cite the plans
they were written for, which are in `writeups/`.

- **`tools/scoperom/`:** `scoperom.asm` and `scoperom.cfg`, the scope ROM; `build.sh`, which assembles it, checks the
  image (`imagecheck.mjs`) and writes `SHA256SUMS`; `prove.mjs`, its proof in AC6502-EMULATOR (its record is
  `PROOF.md`; `SCOPEROM_EMULATOR` or `EMULATOR_DIR` names the AC6502-EMULATOR checkout); `watch.py`, which runs one leg on the scope; `alert.sh`, its
  voice alert (macOS `say`); `probecheck.py`, a check of the probes.
- **`tools/scope/`:** `rigol.py`, `raw.py` and `grab.py`, which the watcher and the probe check import; and SCOPE's own
  scripts, `comp.py`, `delay.py`, `oe.py`, `pulse.py` and `rbcap.py`, which write their results into their working
  folder or `../data/`.
- **`tools/ramrig/`:** `gen.py` writes the firmware for each build, `busmodel.py` is the W65C02S bus model,
  `rigcheck.py` the proof (`PROOF.md`), `riglog.py` the logger, and the `Makefile` builds, proves and flashes. Build
  the scope ROM first: the generator reads `../scoperom/scoperom.bin` and its labels. `README.md` has the commands.
- **`tools/ramsoak/`:** builds against the frozen checker build's BIOS 2.2.0 image and programs
  (`../checker/build/`), which aren't in git; copy that folder from the archive first.
- **`tools/checker/` and `tools/bu.mjs`:** byte for byte as frozen on 2026-11-24. Their SHA-256s are in the archive's
  `FROZEN.json`, and `bu.mjs`'s is in every run's `summary.json` as `host_sha256`. `bu.mjs` reads the frozen build,
  `logs/` and `STEPS.md` beside itself, so it runs only from the archive's `buildup/`, where they are. Here it is kept
  to be read.

Built from here on 2026-11-28, `build.sh` gave `scoperom.bin` with SHA-256 `a301ae63…`, the image the legs ran, and
`make build/normal/ramrig.hex` gave the rig's normal build, `546ff8ad…`.

## Running NT-A

NT-A runs the scope ROM and its watcher on the ACE, as in SCOPEROM's leg L4, in three legs: A1 and A2 with the 2625
directly in U7, and B with it on the ACE Alliance RAM Patch ([ALLIANCE-RAM.md](ALLIANCE-RAM.md#the-next-test-nt-a)).

1. **The ROM.** Build it, and check its hash:

   ```sh
   cd Bench/tools/scoperom
   ./build.sh
   ```

   It must print `a301ae63a1f534cb02e9396837a49d0c2f0987dbf2f66d6a141a0a9ac9581025  scoperom.bin`. The watcher reads
   `scoperom.bin` beside it at the start of a leg, for the hash in its summary, so build it before the first leg.
   `scoperom-fake.bin` is for the emulator only: never burn it. The same image is in the archive as
   `buildup/scoperom/scoperom.bin`. It was burned onto an AT28C256 on 2026-11-27 with the TL866II+
   (`minipro -p AT28C256`), and three read-backs matched. Before a chip goes into U8, read it back three times and
   accept it only when all three match the hash: the programmer's ZIF has misread before.
2. **The machine,** as in SCOPEROM: U8 the scope ROM, J1 at 2 MHz, every SW69 position closed, no cart; the joysticks,
   anything on J22 and the PS/2 keyboard out. U14 the `54AG5VM G4`. On 2026-11-28 U1 still held the second W65C02S
   from leg L8; record which CPU is fitted.
3. **The probes,** with the scope's 10x probes:

   | Channel | Probe | Ground |
   |---|---|---|
   | CH1 | PHI2 at U1 pin 37 | U1 pin 21 |
   | CH2 | D5 at U1 pin 28 | U1 pin 21 |
   | CH3 | D5 at the RAM's pin 17 (on the patch in leg B) | the RAM's pin 14 |
   | CH4 | PA0 at J10 pin 4 | J10 pin 2 |

   `probecheck.py --host ADDRESS` checks them with the machine running BIOS 2.2.0, as before L1.
4. **Each leg.** With the power off, make the leg's change. Start the watcher, then power on:

   ```sh
   python3 watch.py A1 --freq 2 --host ADDRESS \
     --parts "U7 Alliance AS6C62256-55PCN 2625 lot CU38037B05W1G, directly in U7; U14 TI SN74HC00N 54AG5VM G4; U1 ..." \
     --out ../../logs/DATE-nt-a/A1
   ```

   `ADDRESS` is the scope's: it takes its address by DHCP (the default, 192.168.0.168, was right on 2026-11-27, and
   it was 192.168.0.163 on 2026-11-28). Without `--out`, a leg goes to `Bench/logs/DATE-scoperom/LEG/`. The defaults
   are SCOPEROM's: 60 minutes or 20 misses, a reference every 5 minutes, 10 at each end. Read VCC at TP1–TP2 after
   power-on.
5. **At the alert,** read VCC at TP1–TP2 again and each J9 pin with a meter (low means that bit read wrong since
   power-on), then end the leg by creating the file `ACK` in its folder. The watcher takes its last references,
   writes `summary.md` and exits.
6. **Afterwards,** add the session to `LOG.md`. The leg folders' plain-text files go in git; `captures/` doesn't, and
   goes to the archive with the other bulk.
