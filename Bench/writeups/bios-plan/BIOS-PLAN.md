> **Moved 2026-11-28.** The BIOS plan's bench sessions are now in the repositories: the KIM's in AC6502-KIM `Bench/LOG.md` (2026-11-03 and 2026-11-11, with the baselines in `logs/`), the ACE's in AC6502-ACE `Bench/LOG.md` (2026-11-12, with `boots.jsonl`, `rt.jsonl` and `joy.jsonl` in `logs/2026-11-12-bios/` and the scripts in `tools/bios-2.1/`).

# AC6502 — BIOS plan

**✅ Closed 2026-11-12 by the owner; archived to `archive/bios-plan/`.** B1–B5 are done and tested on the real
machines: the KIM on 2026-11-11 (B1, B2, B3, B4), the ACE on 2026-11-12 (B1, B4 with the 2 MHz CF round trip, B5).
Released as BIOS 1.7 and 2.1.0, KC Monitor v1.1, KIMULATOR 1.4.0 and EMULATOR 3.6.0, with the DOCS. `TODO.md` is gone
from both AC6502-BIOS lines. Handed on:
- **The direct `GOTO`/`GOSUB` bug** found on the ACE round: [AC6502-BIOS issue #3](https://github.com/AC6502/AC6502-BIOS/issues/3).
- **The series' words** (open bus, BIOS 1.7, `v1.1`, `$50`): 6502-ASSEMBLY `01-KIM/PLAN.md` §2.42.
- **The serial hang** of 2026-11-12: logged under B4's ACE results, nothing more to do unless it recurs (owner).
- **The KIM Board's ROMs:** the KIM's own chips already hold 1.7 and v1.1, and move to the board at `PLAN.md` P4.1.

The session's bench scripts and per-boot logs are in this folder: `boot.mjs`, `rt.mjs`, `joy.mjs`, `raw.mjs`,
`listen.mjs` (all on `AC6502-PICOVDP/tools/lib/ace.mjs`), and `boots.jsonl`, `rt.jsonl`, `joy.jsonl`.

**Written 2026-11-03; started 2026-11-11 with B1.** The owner agreed items B1–B3 on 2026-11-03. It replaces AC6502-BIOS
`TODO.md`, whose three items were B1, B4 and B5; that file was deleted in the first BIOS commit (`857c95f`).

Read `CLAUDE.md` in this folder and `PLAN.md` P4.1 and P11 first. Tick only your own item. **Since 2026-11-09 this
plan is part of Track A's KiCad step** (`KICAD.md` step 4c), with P11. **One BIOS release (owner,
2026-11-06):** this plan runs in parallel with `PLAN.md` P11, the 2 MHz investigation, and the next BIOS is released
once, after P11's results are in, because 2 MHz may turn up another BIOS issue. **P11 closed on 2026-11-11**
([`archive/p11/P11-RESULTS.md`](../p11/P11-RESULTS.md)): it adds nothing new to this plan beyond B4 (the CF probe, with a 2 MHz CF round
trip on the bench after the release) and B5's count of 50, so the release can go ahead. The KIM Board starts on BIOS 1.6 and
is reprogrammed with that release. The BIOS has two lines: **`main` is 2.x, for the ACE; `v1.x` is for everything else**,
the KIM included, which never takes 2.x.

**The series job from `PLAN.md` P6.3 is finished and committed** (6502-ASSEMBLY `40f8bea`). B1–B3 change what its captures
show, so re-capture at the end if needed.

---

## What was measured

On the owner's working KIM, 2026-11-03, BIOS 1.6, over serial with `AC6502-KIM/Tests/kimctl.mjs`. The baseline is
`kim-baseline-2026-11-03.json`, now beside this file.

**Reads of empty windows return their own high address byte:**

| Read | Result |
|---|---|
| `LDA $981B`, `LDA $9800` | `$98`, `$98` |
| `LDA $9C1B`, `LDA $8C1B`, `LDA $8800` | `$9C`, `$8C`, `$88` |
| `$981B` read ten times, spaced | `$98` every time |

**`$981B` with a Sound Card fitted:**

| | Result |
|---|---|
| Voice 3 set up as the probe does, 16 reads about 1,280 cycles apart, 3 runs | All changing, e.g. `EE CD EC C9 3C 1B 1F CB` |
| Voice 3 silent, 16 reads | `$2A` every time |

`HW_PRESENT` read `$50` both with and without the card; the correct empty value is `$10`. The KIM's Sound Card holds
an ARMSID (owner, 2026-11-11), so every measurement here is of an ARMSID; no real SID has been measured.

**Machine against KIMULATOR 1.3.0:** both ROMs match their files, and all 15 series programs load, run and come back
the same way on both. The only differences are B1 and B2 below.

---

## B1 · `ProbeSID`: stop finding a SID in an empty slot (both lines)

`ProbeSID` reads `SID_OSC3` once and accepts anything but `$00` or `$FF`. An empty slot returns `$98`, so every machine
without a SID sets `HW_SID` and runs the SID setup, writing to the empty IO7 window at every boot. It can also miss a
real SID when its one read lands on `$00` or `$FF`.

**Fix:** with voice 3 running, read `SID_OSC3` several times with a delay between, and accept a SID only if at least
two reads differ. Rejecting `$98` by value as well is cheap insurance, if there's room. This may also cure the ACE
ARMSID missed about once in a dozen boots at 1 MHz (Phase 14, unexplained). Record whether a miss comes at power-on
or after the reset button.

**The 1.x constraint comes first:** every Kernal routine keeps its 1.6 address, checked by five `.assert`s. Only
`PAD_C` (2 bytes) absorbs growth between `ProbeSID` and `NmiVec`, so the new code can't simply grow in place. New
routines go past the vectors, per the comment at the top of `Kernal.asm`. Check there's room in the ROM before
writing it.

*Done when*, on the real machines, tested after enough boots to catch an intermittent miss (ten or more for each
case):

| Machine | Case | `HW_SID` |
|---|---|---|
| KIM | Empty slot | Clear: `HW_PRESENT` `$10` |
| KIM | Sound Card | Set: `HW_PRESENT` `$50` |
| ACE | ARMSID fitted | Set |
| ACE | ARMSID pulled (never yet tried, per `TODO.md`) | Clear |

and the BIOS suite passes on both lines. A test in `tests/probe/` pins it once B3 lets an emulator reproduce the bug.

**Code done 2026-11-11; the bench table above is still to do.** AC6502-BIOS `main` `857c95f` and `v1.x` `823f719`;
both suites pass (2.x 193, 1.x 169). The probe takes up to 8 rounds; each writes voice 3 again and samples `SID_OSC3`
8 times, about 1,280 cycles apart (the spacing measured above), and a SID needs 2 changes between samples. An empty
slot costs about 75 ms at 1 MHz. `$98` isn't rejected by value: a SID's noise reads it one time in 256, and a constant
`$98` already fails. On 1.x the routine moved past the vectors (now at `$B39A`) and its 1.6 bytes stay as padding
(`PAD_S`, a sixth `.assert`, on `ProbeRTC`), so the image differs from 1.6 only there and in `KernalInit`'s `jsr`.
Neither line's version is bumped yet: a ROM programmed from these commits still says 1.6 or 2.0.2, so record its
SHA-256 with each bench result (1.x `c7f6f6b4…`, 2.x `0fe454ae…` at these commits). Also on `v1.x`: `f4fe7e9`, the
README's "A.C. Wright 6502" is now AC6502, as on `main`.

**KIM: passed, 20 of 20 (2026-11-11).** The KIM's AT28C256 programmed with 1.x `c7f6f6b4…`; `HW_PRESENT` read with
`kimctl read 030D` at the KC Monitor after each boot. Before each RESET, `$030D` was set to `$FF`, so every reading is
from a boot that rewrote it.

| Slot | Power-on | RESET | `HW_PRESENT` |
|---|---|---|---|
| Empty | 5 of 5 | 5 of 5 | `$10` every time (1.6: `$50`) |
| ARMSID Sound Card | 5 of 5 | 5 of 5 | `$50` every time |

Bench notes from the session:
- **The TL866II+ dropped I/O5 (pin 17) on reads** until the chip was reseated: the first reads after writing set bit 5 in
  105 and then 4,134 bytes, and nothing else was wrong. After reseating, three reads matched the image exactly. A bad
  read only turns a 0 to a 1, so one exact read proves the chip. Read every EEPROM back more than once.
- The backup read of the 1.6 chip before writing (`4b4154af…` but for 22 bytes of `$80` at `$89CB`–`$89E0`, under the
  I/O windows) came before the reseat, so those 22 bytes are unproven and may be the same fault.
- `kimctl info` reads both ROMs back over serial and takes well over a minute; for `HW_PRESENT` alone use
  `kimctl read 030D`.

**The ACE rows wait for the 2.1.0 bench round** (owner, 2026-11-11): the owner expects the same result there, so B1's
two ACE cases are tested on the ACE with B4 and B5, from the release candidate, not from `0fe454ae…`.

## B2 · The monitor's last character is lost before a program's first print (KC Monitor)

`SerPutc` waits for TDRE and then writes, but the ROM's `Chrout` writes `SC_DATA` first and waits afterwards. A
program whose first `Chrout` comes within a character time of the monitor's last byte overwrites it. *Hello, KIM* prints
`0800: AHELLO` on the machine and `0800: ADHELLO` on the KIMULATOR. Proven: a 1,280-cycle delay before the print
brings the character back (`0800: AX` becomes `0800: A2X`).

**Fix in the KC Monitor** (`AC6502-KIM/Firmware/KC Monitor`, `@Run` in the serial parser, about line 1277): wait for the
transmitter to be empty before launching. Check whether the bounded TDRE wait in `SerPutc` is the right shape to
reuse, since a machine with no terminal must not hang. Changing the BIOS's `Chrout` instead would touch the pinned
addresses (`PAD_B`). Decide whether the monitor's `v1.0` banner changes.

*Done when* `kimctl compare` reports no `Hello, KIM` difference on the machine with the new ROM, and the KIMULATOR
bundles that ROM.

**Code done 2026-11-11: KC Monitor v1.1** (AC6502-KIM `b01b5dc`, `KC Monitor.bin` `4defbbea…`). `@Run` calls
`SerTxDrain`, a bounded wait for TDRE that reuses `SerPutc`'s loop (now `ScWaitTdre`), so the program's first write
can't overwrite the monitor's last byte, and a KIM with no terminal still runs. The banner is `KIM MONITOR v1.1`
(owner, 2026-11-11). On the KIMULATOR with `--card-rom`, all 15 series programs load, run and come back, and Hello,
KIM says `0800: ADHELLO`. `kimctl` gained `--rom` and `--card-rom` for this (`710f32a`); without them `--emu` runs
the KIMULATOR's bundled monitor, not the build.

**KIM: passed (2026-11-11).** v1.1 programmed into the One ROM that stands in for the Keypad Card's AT28C64 (it
has for a while; the AT28C64 works too). `kimctl info` with both `--card-rom` and `--rom` set: the machine's monitor
and visible BIOS match today's images byte for byte. `kimctl compare`, the KIMULATOR booted with the same two
images: Hello, KIM says `0800: ADHELLO, KIM` on both, all 15 programs come back alike, and the only difference is
`HW_PRESENT`, `$50` on the machine against `$10`, because the machine has the ARMSID fitted and the KIMULATOR has no
sound card to fit. Kept as `kim-baseline-2026-11-11.json`, now beside this file. Still to do: the KIMULATOR bundling v1.1,
with B3's release. The banner's `v1.0` is also in the
KIMULATOR's tests and docs and the series (episodes 1, 2 and 14 among others): sort those with the bundling.

## B3 · Both emulators read empty slots the way the real bus does

`Empty.read` returns `0` in AC6502-EMULATOR and AC6502-KIMULATOR, which is why neither showed B1. Return the last byte on
the bus instead. Release this on its own, straight after B1 and B2. Reproduce B1 on the emulator with the old ROM
before relying on the new behaviour.

Things to get right:
- **What "last byte" means:** track it where the bus is driven (`Machine.read` and `write`, around `readBus`), in the
  machine, not the CPU core. `CPU.ts` is byte-identical between the emulators and needs the conformance suites if it
  changes at all, so run them anyway.
- **`Empty.ts` differs between the two repos.** Find out why, and make them consistent.
- **`LEDLatch.read`** also returns `0` and is open bus on the real card, so it should get the same value. `ProbeGPIO`'s
  behaviour at IO6 depends on it (`docs/AGENTS.md`).
- **Snapshots:** the value is machine state. Check the format and determinism tests.
- **Debugger reads** must not move the value, and the debugger shows what it reads. `examples/05-raw-protocol.sh` pins
  `$9400` as zeros.
- **Boot time, a real knock-on:** the empty CF window then reads `$8C`, which has `BSY` set, so every emulated boot
  waits out B4's timeout. On a KIM that's predicted to be about 0.85 s of emulated time. This changes capture timing,
  splash shots and test budgets. It's predicted, not measured, so measure it on the real KIM too.

**Words to update**, because they say open bus is `$00`: episode 13 `SCRIPT.md` lines 820 and 963 and their slides,
`Assets/Tools/verify/01-KIM/13-memory-mapped-io/Shadow.sh`, the series `PLAN.md` and `OUTLINE.md`, the KIMULATOR README's
*Reads return open bus*, and `docs/AGENTS.md`. Search for `open bus` everywhere rather than trusting this list.

*Done when* both emulators read `$98` from an empty `$981B`, a test on each pins it, and a `kimctl compare` against the
machine shows no open-bus differences.

**Worked 2026-11-11.** A card's `read` returns `OPEN_BUS` when it drives nothing; `Machine.bus` (every CPU read and
write) answers for it. `Empty` and `LEDLatch` return it. `peek` shows an empty slot as its address's high byte, what
any CPU read of it gets (the monitor's too), and `peek`/`poke` never move the bus. Snapshots carry `bus` as an
optional field with no version bump: a restored machine's first bus access replaces it, so no program can see it.
`Empty.ts` differed between the repos only in its doc comment's example; the code was and is identical.
- **AC6502-EMULATOR `ddc9962`**, pushed; all 2,519 tests pass. On this build `--empty sound` reproduces B1: BIOS 1.6 and
  2.0.2 read `HW_PRESENT` 127 (`$7F`), the B1 builds 63 (`$3F`). Both BIOS suites pass on it (2.x 193, 1.x 169).
- **AC6502-KIMULATOR: done, not committed.** All but three of 1,621 tests pass; the three are the probe tests, failing
  because the bundled 1.6 finds a SID in an empty slot (B1, reproduced). With the B1 BIOS swapped in they pass. The
  `$8001` keypad tests now show `$80` (open bus, as on the KIM), and two splash tests waited for row 0 but checked
  row 1. Examples 03 and 05 read `$9400` as `$94` four times. Commit with the BIOS that's bundled.
- **The boot-time prediction was wrong.** `StWaitReadyPoll` read `$00` as BSY clear but RDY clear and already looped
  to the full timeout; `$8C` takes the shorter BSY loop. Cycles to `BYTES FREE`, CF slot empty, 3.5.0 → open bus: 1.x
  6,818,760 → 6,229,080, 2.x 1,846,520 → 1,191,320; with a card fitted, unchanged. **For B4:** an empty CF slot costs
  852,800 cycles on a boot (2.x, 1,191,320 − 338,520), 0.85 s at 1 MHz, on every KIM boot.
- **Still to do:** the series' words (below), the releases, and `kimctl compare` against the machine.

## B4 · The CompactFlash probe should wait a fixed time, not a fixed count (next 2.x; from `TODO.md`)

`StInit` waits 65,536 polls of `ST_STATUS`, about 852,000 cycles: 851 ms at 1 MHz. A slower card is recorded as absent.
The ACE's card is found on every 1 MHz boot, but how close it comes to the limit isn't known, and ATA allows a drive 31
seconds. An empty slot reads `$8C` (BSY set) and waits out the whole limit on every boot.

1. **Measure first:** make `StInit` record its poll count in a Kernal variable a user can `PEEK`, and keep that as a
   diagnostic.
2. **Wait a time, not a count:** with `HW_RTC` set, bound it by the DS1511Y's seconds changing about three times.
   Without one, keep the counted loop, lengthened to match.
3. **Decide how long a boot with no card may take.** Treating exactly `$8C` as "no card" is tempting but unproven,
   because a busy card may return any value in the other bits. Check real cards first.

`StWaitReady` and `StWaitDrq` run only after a card is found, so they stay. **On 1.x:** the addresses are frozen, but
**every machine in the family can take a Storage Card on 1.x, the KIM included and the COB certainly** (owner,
2026-11-11), so a slow card is missed there too, and every 1.x boot without a card pays the wait. Measured on the
open-bus emulator: 852,800 cycles, 0.85 s at 1 MHz. **Decided (owner, 2026-11-11): B4 is in 1.7 as well as 2.1.0**,
so 1.7 is held until B4 is done; the KIMULATOR's B3 commit waits for the BIOS it will bundle.

*Done when* the emulator's `Storage` card, given a busy time after reset, is found up to the new limit, a boot with the
slot empty takes the time decided, and the ACE's measured margin is written down.

**Step 1 done 2026-11-11** (`main` `deb84a8`, `v1.x` `469b388`, both suites pass on 3.5.0 and the open-bus build).
`StInit` calls a new `StProbeWait`: one poll of `ST_STATUS` every 100 cycles (counted, and checked on the emulator:
10,000 polls = 1,000,480 cycles), ready when BSY is clear and RDY set, up to `CF_PROBE_LIMIT` polls, default 8,520
(the old 0.85 s). Left for a `PEEK`: `CF_PROBE_POLLS` `$0376–$0377` (`PEEK(886)+256*PEEK(887)`), polls not ready,
0.1 ms each at 1 MHz; `CF_PROBE_STAT` `$0378` (`PEEK(888)`), the first status read. On 1.x it is past the vectors;
only `StInit`'s `jsr` moved. New cases: B1's (fails on 2.0.2 with the open-bus emulator), and the two diagnostics,
on two new profiles that leave a slot empty.

**Step 1's bench:** bench builds with `--asm-define CF_PROBE_LIMIT=50000` (5.0 s), so a slow card is timed rather
than given up on: 1.x `729b6ace…`, 2.x `cd5fad8a…`. For each CF card, on the KIM's Storage Card and on the ACE, several
boots from power-on and from RESET (the card's `/RESET` is the CPU's, so RESET restarts it too), reading `$0376–$0378`
and `HW_PRESENT` each time. Once with the slot empty too: it should read 50,000 and `$8C`.

**Bench, KIM, 2026-11-11** (1.x bench build `729b6ace…`, 1 MHz, read with `kimctl read 0376.0378` at the KC Monitor;
before each RESET `$0376–$0378` were set to `$FF` and, from boot 8 on, read back to confirm):

| Card | Power-on | RESET | First status |
|---|---|---|---|
| No Storage Card | 50,000 (gave up) | — | `$8C` |
| Storage Card, socket empty | 50,000 | 50,000 | `$8C` |
| Promaster 128 MB (early 2000s) | 425.6, 425.6, 425.7 ms | 425.7, 425.8, 425.9 ms (+1 unconfirmed) | `$80` every boot |
| SanDisk Ultra II 2 GB, card A | 543.2, 544.9, 545.1 ms | 460.6 ms ×3 | `$80` every boot |
| SanDisk Ultra II 2 GB, card B | 473.0, 472.9, 473.2 ms | 472.8, 473.1, 472.7 ms | `$80` every boot |

`HW_PRESENT` `$18` with a card, `$10` without (Sound Card out). What it shows:
- **The slowest card is 545 ms**, so the 0.85 s limit (852 ms) has 307 ms to spare at 1 MHz. At 2 MHz the counted
  limit halves to 426 ms and **all three would be missed** (the Promaster by 0.4 ms), which matches the ACE missing its
  card on some 2 MHz boots.
- **A busy card answered `$80` on every boot** (BSY alone); empty, `$8C`. Three cards is a small sample.
- **The Storage Card repeats its registers across `$8C00–$8FFF`**: with SanDisk B ready, `$8C07`, `$8D07`, `$8E07`,
  `$8F07`, `$8C0F` and `$8C47` all read `$50`. Empty, socket or card, each reads its own high byte: `$8C`, `$8D`,
  `$8E`, `$8F`, and `$8C` at `$8C0F`. So "`$8C07` reads `$8C` and `$8F07` reads `$8F`" identifies an empty slot in two
  reads. A card that repeats can't answer two different values at once; one that doesn't repeat leaves `$8F07` open
  bus, and would then have to answer exactly `$8C` itself, which no busy card did.

**Steps 2–3 decided and done 2026-11-11** (owner: the two-read empty-slot test, and a 3.0 s limit). `StProbeWait` reads
`$8C07` and `$8F07` first; `$8C` and `$8F` mean an empty slot, so no wait (`CF_PROBE_POLLS` 0, `HW_CF` clear).
Otherwise up to 30,000 polls: 3.0 s at 1 MHz, 1.5 s at 2 MHz. The RTC-timed wait is dropped: only a card that never
comes ready waits out the limit. `main` `46696cf`, `v1.x` `b5bab59`; both suites pass on both emulators. On the
open-bus emulator a boot with no card reaches `BYTES FREE` in 338,520 cycles (was 1,191,320); on 3.5.0, which reads
`$00`, it waits the 3.0 s. **The other probes can't be fooled by open bus either:** each compares a pattern that differs
from its window's high byte (RTC `$A5`/`$88`, serial `$0A`/`$90`, GPIO `$AA`/`$94`, video 1.x `$A5`/`$9C`, 2.x
`$AC`/`$9C`), and `ProbeRAM` reads after other bus cycles by design.

**BIOS 1.7 committed** (`v1.x` `509234b`, `49be5865…`): B1 + B4; it differs from `b5bab59` only in the version bytes.
**Programmed into the KIM** (three read-backs) and checked: no CF card, a quick boot, 0 polls, `$8C`, `HW_PRESENT`
`$10`, `KernalVersion` minor `$07`; SanDisk A, 5,500 polls (550.0 ms), `$80`, `$18`. Not yet tagged.

**The emulator's slow card, done 2026-11-11** (AC6502-EMULATOR `3657a52`): `Storage.startupMs`, headless
`--cf-busy <duration>`, keeps the card busy after every reset (every register reads `$80`, writes ignored, as ATA says).
1.7 and the 2.x build find a 545 ms card (5,391 and 5,444 polls; each boot reaches the probe a few ms after reset) and
a 2.9 s one, and give up on a 4 s one at 30,000 polls with `$80`. Two BIOS cases pin it on profiles `cf-slow` and
`cf-dead`; both suites pass with them (2.x 198, 1.x 174) on the new build. **Not committed yet:** they need
`--cf-busy`, so they go in with the BIOS CI's `EMULATOR_REF` bump at release (the 1.x copies are in the session's
`v1.x` worktree; the files are `tests/run.mjs` and `tests/probe/the-cf-probe-finds-a-slow-card.mjs`,
`...-gives-up-on-a-card-that-never-comes-ready.mjs`, the same on both lines).

**Still to do for B4:** the ACE's margin and 2 MHz round trip, in the 2.1.0 round.

## B5 · The keyboard encoders' settle delay (next 2.x; from `TODO.md`)

`KB_SETTLE_COUNT` (80) waits about 400 µs at 1 MHz on every `JOY()` read, against the encoders' 100 µs guarantee.
**The count is 50 (owner, 2026-11-11, P11):** the ACE carries 2 MHz as an option again, and 40 would leave exactly
100 µs at 2 MHz, with no margin. 50 gives 125 µs at 2 MHz and 250 µs at 1 MHz. Change the count and its
comment together. It's on `v1.x` too but harmless there, so leave 1.x alone. *Done when* `JOY()` works against a real
board's encoders at the new count.

**Code done 2026-11-11** (`main` `b16d88e`): 50, with the comment rewritten (125 µs at 2 MHz, 250 µs at 1 MHz). The
suite passes; the real encoders wait for the ACE round.

**BIOS 2.1.0 committed** (`main` `ee2f28c`, `991ba3c2…`): B1, B4, B5; the header reads `AC6502 BIOS v2.1`, and the
image differs from `b16d88e` only in the version bytes. Not yet tagged. **The ACE round** (owner's time): program
2.1.0, then B1's two ACE cases (ARMSID fitted and pulled, ten boots each), B4's margin on the ACE's card (`PEEK(886)`
etc., power-on and RESET), a 2 MHz CF round trip (J1 at 2 MHz on a Rev 1.1, or as Rev 1.0 allows), and `JOY()`
against its encoders.

**ACE round, 2026-11-12: the ACE's AT28C256 programmed with 2.1.0.** Two reads before writing matched 2.0.2
(`7a71252d…`) byte for byte (backup kept); minipro's verify passed and three read-backs matched `991ba3c2…`; the
running ROM reads `BIOS v2.1` at `$F291`. Every card fitted, so `HW_PRESENT` `$FF` is the full reading. Read over serial
with `acectl`'s `Ace` library (`HW_PRESENT`, `$0376–$0378`). Before each boot but the first, `$0376–$0378` were set to
`$FF` and only `HW_PRESENT`'s SID bit was flipped against the expected answer (clearing `HW_SC` deafens the machine:
see the bench notes), so every reading is from a boot that rewrote them.

| ARMSID | Power-on | RESET | `HW_PRESENT` | Promaster 128 MB, polls | First status |
|---|---|---|---|---|---|
| Fitted | 5 of 5 | 5 of 5 | `$FF` every time | 4,336–4,339 (433.6–433.9 ms) | `$80` every boot |

**"Pulled" is done with the IO switches (owner, 2026-11-12):** IO7 open on SW69 (IO ENABLE), the way a user disables
a card, rather than pulling the ARMSID. On the Rev 1.0 netlist that leaves the SID's `/CS` (`IO7B`, U9 pin 8) held
high by R35 (1k to VCC), so the IO7 window reads open bus, as with the chip pulled.

| IO7 | Power-on | RESET | `HW_PRESENT` | Promaster 128 MB, polls | First status |
|---|---|---|---|---|---|
| Open | 5 of 5 | 5 of 5 | `$BF` every time (SID clear) | 4,336–4,337 (433.6–433.7 ms) | `$80` every boot |

**B1 on the ACE: passed, 20 of 20.** No miss with the ARMSID enabled, where 2.0.2 missed about once in a dozen boots;
no phantom SID with IO7 open. **B4's margin on the ACE at 1 MHz:** the Promaster comes ready in 433.9 ms at most,
against 3.0 s (30,000 polls), so 2.57 s to spare; it was 426 ms on the KIM. The per-boot log is in the session's
scratchpad (`boots.jsonl`); the readings are all here.

**B4 at 2 MHz and the 2 MHz CF round trip: passed (2026-11-12).** J1 on pins 2–3 (2 MHz), the 74HCT00 in U14, IO7
open (Rev 1.0's SID stays on 1 MHz). The probe found the Promaster on all 6 boots (3 power-on, 3 RESET): 8,595–8,604
polls, 429.8–430.2 ms, `$80` first, `HW_PRESENT` `$BF`; twice the 1 MHz count for the same time, which also shows the
CPU at 2 MHz. 2.0.2's counted limit was 426 ms there. **Round trip:** ROM `$C000–$FFFF` (16 KB) `BSAVE`d to files on
CF disk 1 (disk 0 left alone), `BLOAD`ed into RAM `$2000` after loading a 16 KB `ZERO` file there (spot-checked, so
no stale copy could pass), sent back over XMODEM (`BSAVE` with no name) and compared on the Mac with the image:

| Written at | Read at | Files | Bytes differing |
|---|---|---|---|
| 1 MHz | 1 MHz | `RT1M` | 0 |
| 1 MHz | 2 MHz | `RT1M`, twice | 0, 0 |
| 2 MHz | 2 MHz | `RT2M`, `RT2A`, `RT2B`, `RT2C` | 0 each |
| 2 MHz | 1 MHz | the same four, then all of them again after the hang below | 0 each |

`BLOAD` of 16 KB: 1.1 s at 1 MHz, 0.96 s at 2 MHz. Back at 1 MHz the probe read 4,300 and 4,299 polls.

**One serial hang, unexplained, not reproduced:** back at 1 MHz, the fourth check's `PEEK` line got no answer and
the ACE stayed deaf to serial until RESET (the screen wasn't watched). It came after three checks' XMODEM sends and
that check's `ZERO` `BLOAD`. The 6 checks after RESET (about 25 serial exchanges and 6 XMODEM sends) all passed. One
event: logged, no theory. Reopen if serial goes deaf again after XMODEM or a CF load.

**Bench lessons:** BASIC on the ACE is far too slow for a 16 KB loop (`FOR`/`POKE` over 16 KB took over 7 minutes
at 1 MHz), so compare on the Mac over XMODEM. Never write `"#END#"` literally in a program line: `Ace.query` strips
everything up to its last `"#END#"` as an echo. A typed `RUN` abandons the rest of its line.

**B5 at 1 MHz: passed (2026-11-12).** `JOY(1)` and `JOY(2)` read in a direct-mode loop while an encoder was kept
busy; no stick fitted, so every read must be 255. The built-in keyboard (port B's encoder, `JOY(1)`'s port), letters
typed through the run: 1,500 reads of each, all 255. The PS/2 keyboard (port A's, `JOY(2)`'s), space bar through the
run: 600 reads of each, all 255; the keyboard was proved working first (`PRINT "HELLO"` typed on it, echoed and
answered on serial). Untouched: 100 and 20, all 255. Typing during a direct-mode loop fills the input buffer, and when
it floods the Kernal drops serial output by design (`ScFlooded`), so the loop's own `PRINT` can be lost: read the
counters back afterwards, and type only spaces, since a Return runs the typed text and random letters hold keywords
(`RUN`, `CLR`) that clear the variables.

**B5 at 2 MHz: passed (2026-11-12),** the tight case (125 µs against the encoders' 100 µs). J1 on 2 MHz, confirmed
by the CF probe's 8,603 polls. Space bar through each run, 1,200 reads of each port per run: the built-in keyboard,
all 255; the PS/2 keyboard, all 255. **B5 is closed:** `JOY()` works against both of the ACE's encoders at 50, at
1 MHz and 2 MHz. No joystick was fitted, so the 0 bits a stick gives weren't seen; that path didn't change in B5.

**The ACE round is done:** B1's two ACE cases, B4's margin and its 2 MHz round trip, and B5. Test files `RT1M`,
`RT2M`, `RT2A`–`RT2C` and `ZERO` are on the Promaster's CF disk 1; disk 0 was never written. Carried into the repos:
AC6502-ACE `1001987` (README: the 2 MHz CF sentence, *Known limits* rewritten for 2.0.x against 2.1.0 with these
results, first boot `v2.1`; derived-check 0 faults) and AC6502-DOCS `df28cd2` (`the-ace.md`'s 2 MHz CF sentence, A82;
`verify` 155/155).

**Found on the ACE, 2026-11-12, not yet worked: a direct `GOTO` or `GOSUB` does nothing** (2.1.0; 1.7 unchecked).
Typed at the prompt, `GOTO 11` and `E=7:GOSUB 11` print `OK` and run nothing; `RUN 11` runs line 11. `BasCmdGoto`
only moves `TXTPTR`, and with `BAS_CURLIN+1` still `$FF` `BasNewstt`'s `@endLine` takes the line as a finished direct
line and goes to `BasReadyLoop`: the bug `RUN <line>` had and `@withLine` fixed (`BASIC.asm` ~7287). msbasic runs a
direct `GOTO`. Needs a case in `tests/console/` and the fix on both lines. **Reproduced in emulator 3.6.0 on both
lines** (`v2.1.0` and `v1.7`: direct `GOTO 30` and `GOSUB 20` fail, `RUN 30` passes; the cases were run locally and
not committed). **Filed as AC6502-BIOS issue #3** (owner, 2026-11-12), with the cause and what the fix needs.

**Owner, 2026-11-12:** the serial hang needs nothing more for now; the test files stay on the Promaster, which is a
test card.

---

## Decisions for the owner, at the start

1. **Decided (owner, 2026-11-04): BIOS 1.7**, not another reissue of 1.6, so a machine can say which it runs. 1.6 has been reissued
   in place several times, so only its SHA-256 tells them apart (KIMULATOR `assets/roms/README.md`). The series follows: episode 14
   prints the version from `KernalVersion` (`A=$01`, `X=$06`) and says it aloud. Its script, shot lists, slides, program card and verify
   script all name 1.6, as do `Programs/kim.inc`, notes in episodes 10, 13 and 15, the series `PLAN.md` and `ROADMAP.md`. Sort those
   by hand: a dated correction note about 1.6 stays true and stays as it is. The VO is still the temporary `say` read (`PLAN.md` P6.3), so
   nothing recorded is lost. The KIMULATOR's and EMULATOR's docs and tests name 1.6 too.
2. **Decided (owner, 2026-11-11): BIOS 2.1.0**, with B1, B4 and B5 in that one release, so B1 waits for B4.
3. **The C ports:** see the sweep below.
4. **Decided (owner, 2026-11-11): the KC Monitor's banner changes with B2** (`v1.0` to `v1.1`). It's a fix, but the
   family versions by minor revision, not by patch.
5. **For B4, later:** how long a boot with no CF card may wait for one. The owner decides once real cards' times are
   measured.

## Rollout

**Worked 2026-11-11.** Done:
- **AC6502-BIOS:** tags and GitHub releases `v1.7` (`387d29d`, `49be5865…`) and `v2.1.0` (`6f9e137`, `991ba3c2…`,
  latest). CI pinned to EMULATOR `v3.6.0` on both lines, with the held `cf-slow`/`cf-dead` cases (`main` `0e733e4`,
  `v1.x` `b6eb5c9`). Found on the way: the INKEY case waited for a prefix of its answer and failed 3 of 4 `main`
  runs once the new profiles loaded CI's runner; fixed on both lines (`6f9e137`, `387d29d`).
- **AC6502-KIMULATOR 1.4.0** released (signed, notarized; 4 builds): B3's open bus, BIOS 1.7, KC Monitor v1.1
  (`ec933f2`). Two tests had passed by the boot's timing (the splash's row 1, the flood's last line) and now wait
  properly; the paste transcripts are re-pinned (banner, and which echo a flooded ring drops).
- **AC6502-EMULATOR 3.6.0** released (signed, notarized; 4 builds): open bus, `--cf-busy`, BIOS 1.7 and 2.1.0
  (`ce07871`), goldens re-captured on their own (`f4d7a5f`: 7 of 19 moved, the header and 2.1.0's ~8,000 extra
  boot cycles behind the SID probe). **AC6502-PICOVDP** re-synced its oracle (`6c87261`, 28/28).
- **Includes:** AC6502-ASM `6502.inc` (1.7) and `6502-VDP.inc` (2.1.0) with `CF_PROBE_POLLS`/`CF_PROBE_STAT`, both
  passing `check-include.py` against their tag; copied to AC6502-CRT, PRG, BIN and C. `6502-KIM.inc` no longer says a
  KIM can't take the family's other cards.
- **Not installed on this Mac:** macOS App Management refused writes to `/Applications` from this session; both apps
  there are still the previous, intact versions. The owner installs from the dmgs in each repo's `dist/`.

- **AC6502-DOCS** (`59d9b91`, CI verify and deploy green): pinned to emulator 3.6.0 (`data/emulator.json` and
  `EMULATOR_REF`), facts from the `v2.1.0` tag, cards and the boot-flow diagram regenerated, the header `v2.1` in every
  transcript, the three 3.5.0 transcripts re-run, `boot-header`/`wozmon` screenshots and the `PALETTE`/`VREG` pictures
  re-captured (only the header moved), `sys-registers` prints minor 1. The COB, DEV, VCS and KIM pages say BIOS 1.7
  and that the BIOS 1.6 edition holds for it (owner, 2026-11-11: pin the new versions; the edition keeps its name);
  the PicoCalc page stays on 1.6 until its firmware carries 1.7 (owner: no hurry, not tracked here). ACCURACY A81.
- **KC Monitor `kim.inc`** says BIOS v1.7 (AC6502-KIM `40a7d9a`; the ROM is byte-identical). The series' `kim.inc` and
  episodes wait in 6502-ASSEMBLY `PLAN.md` §2.42 (owner: logged for later).
- **CI found two more prefix waits** on `v1.x` once 3.6.0's profiles loaded the runner: the Monitor's L and T cases
  waited for a `. ` the echo also starts with (`dd872b1`; FINDINGS updated on both lines, `77f8e5f`, `5003dac`).

Each new ROM has to reach everywhere it's copied. Update these together:

| What | Where |
|---|---|
| BIOS 1.x | AC6502-BIOS `v1.x` and its tag; KIMULATOR and EMULATOR `assets/roms/BIOS.bin` and `src/renderer/public/roms/BIOS.bin`, with the digest and history in each `assets/roms/README.md`, and each `BundledROM.test.ts` |
| BIOS 2.x | AC6502-BIOS `main` and its tag; EMULATOR `BIOS2.bin` (both places), its goldens, and `data/boot.json` and other generated DOCS facts (`npm run facts`) |
| KC Monitor | AC6502-KIM `Firmware/KC Monitor`; KIMULATOR `KCMonitor.bin` (both places), with its digest |
| Releases | KIMULATOR and EMULATOR new versions; DOCS pins and `EMULATOR_REF` in `verify.yml`; AC6502-BIOS CI's `EMULATOR_REF` |
| Machines | The owner programs the EEPROMs: the KIM's AT28C256 and AT28C64, and the KIM Board's when it's built; the ACE's |
| Series | Any `$50`, `$10`, `BIOS v1.6` or open-bus wording; re-render, re-derive and re-capture what changed |

## Consistency sweep, before closing

**Answered 2026-11-11:**
- **Other copies of the BIOS:** the PicoCalc's `bios_rom.h` is 1.6 and goes to 1.7 when the owner flashes it (owner:
  no hurry). The DB Emulator embeds no ROM; it loads `ROMs/BIOS.bin` from its SD card, so 1.7 there is a file copy.
- **Other models of the bus:** the DB Emulator fits all eight cards, so it has no empty slot, and an unmapped read
  leaves its last bus byte in place. The PicoCalc is a gadget and is left as it is.
- **Other probes:** each read-back pattern differs from its window's open-bus byte (RTC `$A5`/`$88`, serial
  `$0A`/`$90`, GPIO `$AA`/`$94`, video `$A5` or `$AC` against `$9C`), and `ProbeRAM` reads after other bus cycles by
  design; both suites pass on the open-bus emulator.
- **`SerPutc`-and-`Chrout` mixes:** B2 needs a routine that waits for TDRE before writing, followed by one that writes
  first. The BIOS's Wozmon prints through `Chrout`, and AC6502-WOZMON's `ECHO` writes and then waits, so neither leaves a
  byte to be overwritten; the KC Monitor's `SerPutc` was the only one.
- **`tests/FINDINGS.md`:** its two open findings (WAI/STP, the PICOVDP font) don't touch this work; the recurring
  prefix-wait finding is updated.

**B3 done 2026-11-11.** Both apps installed by the owner (EMULATOR 3.6.0, KIMULATOR 1.4.0, signatures verify). The KIM
in its standard setup (Serial Card only; BIOS 1.7, KC Monitor v1.1) against KIMULATOR 1.4.0: `kimctl compare` reports
**0 differences** (`HW_PRESENT` `$10` on both, both ROMs match, all 15 programs alike, Hello, KIM `0800: ADHELLO` on
both; kept as `kim-baseline-2026-11-11-kimulator-1.4.0.json`), and the empty windows read alike: `$981B` `$98`,
`$9400` `$94`, `$8C07` `$8C`, `$8F07` `$8F`, `$8001` `$80`, `$9C1B` `$9C`.

**What's left before this plan closes:** the ACE round on 2.1.0 is done (2026-11-12, all passed; see B5's end). Left:
the direct `GOTO`/`GOSUB` bug found that day (under B4's ACE results), then P4.1 in `PLAN.md`, and archive this file.

The owner's rule (`CLAUDE.md`): the same fault elsewhere is the same issue. Before closing this plan, look at:
- **Other copies of the BIOS:** `AC6502-PICOCALC/src/rom/bios_rom.h`, and whatever the DEV's DB Emulator loads.
- **Other models of the bus:** the PicoCalc and the DB Emulator's empty slots read something too. The PicoCalc is a
  gadget that never drives the spec, so it may reasonably stay as it is, but say so rather than leaving it unexamined.
- **Other probes:** `ProbeSerial`, `ProbeGPIO` and `ProbeRTC` compare a written value with what reads back, so a floating
  bus should fail them. That was checked by reading the code, not on the bus. `ProbeRAM` wasn't read at all.
- **Other programs mixing `SerPutc` and `Chrout`-style writes:** B2 may not be the only place.
- **`AC6502-BIOS/tests/FINDINGS.md`:** open findings there may touch this work.

## Bench notes

- **KIM:** FTDI at `/dev/cu.usbserial-FTDMBHZ7`, 19200 8-N-1. `kimctl info`, `read`, `write`, `run`, `programs`, `compare`.
  Over serial, `ESC` reaches the monitor from anywhere, but **only a person can press RESET**, so a hung machine or a
  boot test needs the owner.
- **`ESC` doesn't unhook `IRQ_PTR`.** A program that hooks it and is stopped by `ESC` leaves it aimed at RAM, and loading
  over the handler hangs the machine. `kimctl programs` restores it. By hand, reset first.
- **Serial can't see** the lamps, the LCD or the keypad. Ask the owner to look.
- **Never clear `HW_SC` (bit 4 of `HW_PRESENT`) on a running machine:** the IRQ handler then skips the serial card,
  its interrupt is never cleared and the machine goes deaf until reset (ACE, 2026-11-12, arming `$030D` with `$00`).
  To prove a boot rewrote `HW_PRESENT`, flip only the bit under test.
- **ACE:** `AC6502-PICOVDP/tools/acectl.mjs`, BIOS 2.0 over serial. `HW_PRESENT` is `$030D`, 781 in BASIC.
- **After a build for release:** `npm run dist` removes `node_modules/@serialport/bindings-cpp/build`, and an app started
  from VS Code's terminal needs `ELECTRON_RUN_AS_NODE` unset.

*This plan is done when* B1–B5 are closed, the rollout table is true, the sweep is answered, `TODO.md` is gone, and P4.1
in `PLAN.md` says so. Then archive this file.
