> **Archived 2026-11-28.** Copied as it stood to AC6502-ACE `Bench/logs/2026-11-24-buildup/STEPS.md`, beside the runs it closes; the sittings are in `Bench/LOG.md`.
# STEPS: one row per step closed (bu.mjs close)

## Before step −1 (2026-11-24, the owner)

- **The machine:** step −1 as BUILDUP.md has it: everything fitted, the VGA cable in, no cart, no keyboard, no scope
  probes. U14 is the `54AG5VM G4`, J1 is at 2 MHz, and every SW69 position is closed.
- **The FTDI cable** is in. From here on it is never unplugged.
- **U7 pin 22:** straightened and back in its socket. Inspected at the bend: no crack.
- **`RESB`:** there was no pull-up under the board, so the 10k from J18 pin 3 to pin 2 is the line's only one. The
  button is from pin 3 to pin 1.
- **U8 verified** (2026-11-24, TL866II+, `minipro -p AT28C256 -r`): three reads, all identical to
  `checker/build/bios-2.2.0.bin` (SHA-256 `ff71d418…62181`, md5 `4f3e45bd…`). The reads are in `logs/u8-verify/`.

## Before step −1C (BUILDUP.md, Amendment A1)

- **The cart as found** (2026-11-24, Flash Helper, `6502-flash read --size 1M`): three reads that agreed with each other
  (crc32 `d4c39e3e`) but differed from the pinned `CartReads-1M.crt` (crc32 `c39505a9`) at one byte: `$FD55E` (8 KB
  bank 126, on U2) held `$F5` where the image has `$47`. The bits moved both ways, so that sector had been erased and
  rewritten since the 2026-11-22 verify. The owner has never programmed the cart. The reads are in
  `logs/cart-verify/read1-3.crt`.
  - **Almost certainly the read fault, written into flash.** The soak's `writecheck`
    (`archive/p11/cart-reads/writecheck.asm`, section 8 FLASHPGM, run on 2026-11-22 and 11-23 with this cart in) uses
    exactly this sector as scratch: bank `$7E` at `$D000`–`$DFFF`. It saves the sector to RAM at `$4000` with
    `LDA $D500,X` and the like, running from RAM, then erases it, tests, and writes the saved copy back.
  - The operand's high byte `$D5` is fetched from RAM, and the next cycle reads the cart: the fault's shape. With D5
    read as 1, the read went to `$F55E` in the fixed bank, where the loader image holds `$F5` across the whole page.
    So `$F5` was saved in place of `$47` and written back. The restore check compares the sector with that same saved
    copy, so it couldn't see the change.
  - Not shown: which round did it. `writecheck` is the only ACE program on record that erases this sector.
- **Reprogrammed** with the pinned image (owner, 2026-11-24): `6502-flash program --verify` matched every byte. Then
  three complete reads, all identical to the image (SHA-256 `cb4adfbf…`, `logs/cart-verify/after-try1,2,4.crt`). One
  read in between stopped on the Helper's known `READ_PAGE` timeout and is not counted.

## After step −1C (2026-11-24)

- **The cart, read back on the Flash Helper after both runs:** three reads, all identical to the pinned image (SHA-256
  `cb4adfbf…`, `logs/cart-verify/post1c-try1-3.crt`). Nothing rewrote the cart during −1C. The Helper first stopped
  answering at all, even `id`; a USB replug by the owner brought it back.

## Where the first sitting stopped (2026-11-25 00:35 UTC)

- **The machine as left:** the full machine, as at −1C. Everything fitted: the Alliance in U7, U14 the `54AG5VM G4`,
  J1 at 2 MHz, the CF adapter and card, the 1 MB cart in J17, the VGA cable in.
- **Next sitting** (BUILDUP.md, A7): verify the cart on the Flash Helper (three reads matching `CartReads-1M.crt`).
  Then repeat the full machine unchanged (`run -1c A|B --hw FF --cart`, expect a fail), then −1L (U15 out, U21 and
  U22 in, `--hw FC`). A7's proposed pull-up test is dropped (2026-11-25): R27, 10k, is already on U15 `/CE`.
- **The ACE goes silent before run B,** on 8 of 13 cart run-B starts. After run A the loader prints `XMODEM RX READY`
  and NAKs; then, once the runner has closed the port and the next run opens it, nothing comes until a J18 reset. Seen
  with either RAM chip and at most steps (not at 0CF, L1, the first L2, the first −1C or the second −1H). Not yet
  explained; it doesn't affect any counted run. A test is planned once the build-up is done: open and close the port
  with the loader idle and watch the NAKs.

## The second sitting (2026-11-25)

- **The cart, verified on the Flash Helper** before any run (`6502-flash read --size 1M`): three complete reads, all
  identical to the pinned image (SHA-256 `cb4adfbf…`, `logs/cart-verify/s2-try1,2,5.crt`). Reads 3 and 4 stopped
  on the Helper's known `READ_PAGE` timeout and aren't counted. `id` answered between them (U1 and U2 `$BF $B7`).
- **The 512 KB cart, for A8** (Flash Helper, during −1L run B): `id` U1 `$BF $B7`, U2 not fitted. As found it held
  `BankedDemo-VDP-512K.crt` from AC6502-ASM (three identical reads, crc32 `5b5213cc`, `logs/cart512-verify/try1-3.crt`).
  Programmed with `CartReads-512K.crt` (owner's go-ahead; `program --verify`: every byte matches), then three complete
  reads, all identical to it (SHA-256 `69eebfed…`, `logs/cart512-verify/after-try1-3.crt`).
- **The 512 KB cart after −1L512** (Flash Helper, during A8 step 4's run A): three complete reads, all identical to
  `CartReads-512K.crt` (`logs/cart512-verify/post1l512-try1,3,4.crt`). Read 2 stopped on the Helper's `READ_PAGE`
  timeout and isn't counted. Nothing wrote to the cart during its runs.
- **U20 fitted backwards for 0CFLT** (2026-11-25, about 18:48 UTC). U20 is the VDP's select, a 74HC138. Turned
  180°, its VCC pin sat on GND and its GND pin on VCC (reverse supply). Its outputs sat on PHI2 (socket pin 6), RWB
  (1), IO8B (2) and CSWB (15), and an input on CSRB (14). PHI2 and RWB were clamped mid-rail, so the clock stopped
  and the ACE sent nothing.
  - **Time powered, the owner's account:** power on, a J18 reset, VCC read **4.93 V** (sagging under U20's reverse
    current), then powered off at once: **under 30 seconds** in all. (The start reading first relayed for 0CFLT was
    5.15 V; the owner's account of the incident gives 4.93 V.)
  - 0CFLT run A (`step0cflt-2026-11-25T18-49-32-A`) waited with the board mostly off, never received a byte, was
    stopped by the host, and isn't counted.
  - **Stressed:** U20 (reverse-powered: replace, never reuse); U5's 2 MHz output (drives PHI2 through J1); U1's RWB
    output; U19's `$9C00` output (IO8B through SW69). Inputs on those nets saw only mid-rail levels.
  - **Boot check** with U20 and U3 out (U9 and the VGA cable in): the cart's loader came up after a J18 reset
    (`CART-READS LOADER`, `XMODEM RX READY`, NAKs). The CPU, clock, RAM, ACIA and cart reads work.

## Where the second sitting stopped (2026-11-26 05:53 UTC)

- **The machine as left:** 0X, the base and the Alliance only. In: U1, U7 (the Alliance), U8 (BIOS 2.2.0), U4,
  U10, Y1, X1, U5 (J1 at 2 MHz), U11, U14 (the `54AG5VM G4`), U16, U19, U17 and the RAM Patch, the J18 reset parts,
  and the CF adapter in J21 with no card. Out: everything else, including U18, the CF card and any cart. U3 and the
  fresh U20 (a 74HC138) have been off the board since A13 step 2. The 1 MB cart and the 512 KB cart are off it too.
- **What the sitting showed, pass against fail only:**
  - The smallest failing machine is the base with the Alliance and the RTC (0CFRXNC, no cart, no CF card).
  - The base with the Alliance alone (0X) was clean in two runs. The Hitachi in U7 was clean on 0CFR.
  - Not needed on the small machines: U15, the latches, the talkers, the VIA and ATmega, the 1 MB cart (the 512 KB
    fails too), any cart, the CF card.
- **Next sitting** (BUILDUP.md, A19 and A17):
  1. Repeat the last step unchanged: 0X (`run 0x A|B --hw 10`, no `--cart`), expect clean.
  2. The RTC's A/B/A, last leg: U18 back in (= 0CFRXNC, `run 0cfrxnc A|B --hw 14`), expect a fail.
  3. If it fails: A17's VCC sweep on 0CFRXNC (base, Alliance, RTC; no cart, no CF card) from a bench supply set by
     hand: 5.15, 5.05, 4.95, 4.85, 4.75 V, then 5.15 V again, at TP1–TP2. `run 0cfrxnc-<level> A|B --hw 14`.
  - No cart is used, so the Helper check of the cart isn't needed.
- **Voice alerts** (owner's request): the scratchpad wrappers `runsay.sh` (cart) and `runsay-nocart.sh` speak a
  J18 prompt (cart runs only), the start and the verdict. They live in this session's scratchpad and may be gone.
- **The ACE went silent before a cart run's run B** on most steps again today, and once refused an XMODEM block
  ten times (A16 step 4). Not explained; no counted run was affected. The planned port open/close test still stands.

## The third sitting (2026-11-26)

- **Nothing left running from the second sitting:** all 60 of its background commands had finished, and nothing held
  the FTDI port. The checker opens the port without an exclusive lock, so no serial listener or monitor runs during
  a run.
- **0X repeated unchanged** (A19 step 2a): FAIL, on run B's section 8 sum (see its row). BT1 holds a cell, 3.22 V
  (owner).
- **The RTC review** (the DS1511Y datasheet, BIOS 2.2.0, the checker) found that the checker's device sections run only
  when the BIOS reports their part, so the RTC's A/B/As also switched section 11 on and off. A20 records it.
- **The 1 MB cart, verified on the Flash Helper** before 0CFR (A20 step 0): `id` U1 and U2 `$BF $B7`; three complete
  reads identical to the pinned image (SHA-256 `cb4adfbf…`, `logs/cart-verify/s3-try2,3,4.crt`). Read 1 stopped on
  the Helper's known `READ_PAGE` timeout and isn't counted.

| Step | Closed (UTC) | Parts | VCC start → end | Run A | Run B | Step | Note |
|---|---|---|---|---|---|---|---|
| -1 | 2026-11-24 14:52 | the full machine as built, VGA cable in, no cart (the positive control) | 5.14 → 5.14 V | clean | clean | **clean** | Positive control did not find the fault (no cart); owner agreed to re-test with the cart in, by amendment |
| -1c | 2026-11-24 15:41 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 92 mismatches (+2) | fail: section 1 (ROMREADS): 58 mismatches (+4) | **FAIL** | Amendment A1: step -1 + the 1 MB Flash Cart. The positive control finds the fault (D5/D4 0 read as 1) |
| -1h | 2026-11-24 16:41 |  | 5.15 → 5.16 V | clean | clean | **clean** | Amendment A2 part 1: -1C with the Hitachi HM62256LP-70 in U7, nothing else changed. Alliance pin 22 uncracked on removal. Run B's first attempt got nothing from the ACE for 10 min after run A (loader silent; no summary, not counted); J18 reset, then B repeated |
| -1c | 2026-11-24 17:20 |  | 5.16 → 5.14 V | fail: section 1 (ROMREADS): 304 mismatches | fail: section 1 (ROMREADS): 532 mismatches | **FAIL** | A2 part 1, the third leg of the A/B/A: the Alliance back in U7 (pin 22 uncracked). Fails again, at a higher rate after the reseat (304, 532), mostly D4 now. Run B started only after a J18 reset: the ACE was silent after run A, as at -1H |
| -1h | 2026-11-24 17:51 |  | 5.16 → 5.15 V | clean | clean | **clean** | A3: the Hitachi again, after a reseat; clean again. Alliance pin 22 uncracked. Silence between runs: after run A the log ended with 1 NAK at first -1C and here (B started), 2 NAKs at first -1H and -1C again (B silent until J18 reset); gaps 4-10 s in all four |
| -1nc | 2026-11-24 18:34 |  | 5.16 → 5.15 V | clean | clean | **clean** | A4 test 1: -1C's machine with the CF card out of its adapter, Alliance in U7 (pin 22 uncracked). Clean. Run B started only after a J18 reset: the ACE was silent after run A (run A's log ended with 1 NAK) |
| -1c | 2026-11-24 19:17 |  | 5.15 → 5.14 V | fail: section 1 (ROMREADS): 105 mismatches | fail: section 1 (ROMREADS): 89 mismatches | **FAIL** | A4 test 1, the card back in after -1NC: fails again (105, 89). The CF card is needed: in fails, out clean, back in fails. Run B started only after a J18 reset (one attempt timed out with no output; not counted) |
| 0cf | 2026-11-24 20:27 |  | 5.18 → 5.17 V | clean | clean | **clean** | A4 test 2: the base + the cart + the CF adapter and card, Alliance in U7. Clean: the three are needed but not enough. Start VCC 0.03 V above the last step's (-1C, 5.15). Run B started without a reset |
| t1 | 2026-11-24 21:05 |  | 5.16 → 5.16 V | clean | clean | **clean** | A6 T1: 0CF + U9, U3 with U20, the VGA cable. Clean: the talkers aren't enough. Start VCC 0.02 V below 0CF's. Run B started only after a J18 reset (ACE silent after run A) |
| l1 | 2026-11-24 21:33 |  | 5.16 → 5.15 V | clean | clean | **clean** | A6 L1: T1 + U2 (VIA) and U6 (ATmega). Clean. Start VCC the same as T1's. Run B started without a reset |
| l2 | 2026-11-24 22:01 |  | 5.16 → 5.16 V | clean | clean | **clean** | A6 L2: L1 + U18 (RTC). Clean: only U15, U21 and U22 (the banked RAM and its latches) are left out. Start VCC 0.01 V above L1's end. Run B started without a reset |
| -1c | 2026-11-24 23:14 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 1576 mismatches | fail: section 1 (ROMREADS): 1729 mismatches | **FAIL** | A6: L2 + U15, U21, U22 (the banked RAM and its latches) = the full machine. Fails (1576, 1729): the banked group brings the fault back. Run B started only after a J18 reset (one attempt timed out with no output; not counted) |
| l2 | 2026-11-24 23:54 |  | 5.16 → 5.16 V | clean | clean | **clean** | A6 A/B/A, middle leg: U15, U21, U22 out again after the full machine failed. Clean again. Run B started only after a J18 reset |
| -1c | 2026-11-25 00:43 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 1833 mismatches (+2) | fail: section 1 (ROMREADS): 1811 mismatches (+2) | **FAIL** | A6 A/B/A, last leg: U15, U21, U22 back in. Fails again (1833 + 1 WRITE, 1811 + 1 WRITE). The banked group is confirmed needed. Run B started only after a J18 reset |
| -1c | 2026-11-25 14:31 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 888 mismatches | fail: section 1 (ROMREADS): 1685 mismatches | **FAIL** | A7, sitting 2's opening repeat of the last step, unchanged, after the cart was verified (3 Helper reads). Fails again (888, 1685), ROMREADS only, pages $CF/$D7/$EB. Start VCC the same as the last step's end (5.16). Run B started without a reset |
| -1l | 2026-11-25 15:03 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 1834 mismatches | fail: section 1 (ROMREADS): 1845 mismatches | **FAIL** | A7: the full machine with U15 out, U21 and U22 in. Fails (1834, 1845), ROMREADS only, pages $DB and $D7 now. U15 isn't needed: the latches with the rest are enough. Start VCC the same as -1C's end (5.16). Run A started without a reset; run B only after a J18 reset |
| l2 | 2026-11-25 15:35 |  | 5.16 → 5.16 V | clean | fail: section 1 (ROMREADS): 1 mismatches | **FAIL** | A7/A8 step 1: the latches out after -1L (U15, U21, U22 all out). Expected clean, but run B had 1 mismatch (pass 1753, $DB read as $FB: D5, with $00 before), so the step FAILS. The banked group isn't strictly needed. Start VCC the same as -1L's end (5.16). Both runs started without a reset |
| l2 | 2026-11-25 16:11 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 1 mismatches | clean | **FAIL** | A9: L2 rerun, unchanged, after its first close failed. Run A 1 mismatch (pass 1139, page $DB, the cmp read), run B clean: FAIL again. Without the banked group the fault is rare (0-1 a run, always $DB), not gone. Start VCC the first close's end (nothing touched). Run A started without a reset; run B only after a J18 reset |
| -1l | 2026-11-25 16:39 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 1583 mismatches | fail: section 1 (ROMREADS): 1595 mismatches | **FAIL** | A8 step 2: U21 and U22 back in after L2 (the latches' A/B/A, third leg). Fails again (1583, 1595), pages $DB and $D7. The latches raise the rate about a thousandfold (L2: 0-1 a run). Start VCC the same as the L2 rerun's end (5.16). Both runs started without a reset |
| -1l512 | 2026-11-25 17:08 |  | 5.16 → 5.16 V | clean | clean | **clean** | A8 step 3: -1L's machine with the 512 KB cart (CartReads-512K.crt, verified) in place of the 1 MB. Clean (0, 0), where the 1 MB gave 1583 and 1595 just before. Start VCC the same as -1L's end (5.16). Both runs started without a reset |
| -1l | 2026-11-25 17:39 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 1098 mismatches | fail: section 1 (ROMREADS): 567 mismatches | **FAIL** | A8 step 4: the 1 MB cart back after -1L512 (the cart's A/B/A, third leg). Fails again (1098, 567), pages $DB and $D7. The 1 MB cart is needed, not just a cart: 1583/1595, then 512 KB 0/0, then 1098/567. Start VCC the same as -1L512's end (5.16). Run A started without a reset; run B only after a J18 reset |
| -1l512 | 2026-11-25 18:15 |  | 5.16 → 5.16 V | clean | clean | **clean** | A11: -1L512 rerun, unchanged. Clean again (0, 0): the 512 KB cart is 4 clean runs of 4 on the machine where the 1 MB cart gave 567 to 1595. Start VCC the same as the last step's end (5.16). Run A started without a reset; run B only after a J18 reset |
| 0cfl | 2026-11-25 18:49 |  | 5.18 → 5.18 V | clean | clean | **clean** | A10: 0CF + U21, U22 (base, Alliance, 1 MB cart, CF adapter and card, the latches; no talkers or listeners, no U15). Clean (0, 0): something among the talkers and listeners is needed too. Start VCC 0.02 V above the last step's end (5.16). Both runs started without a reset |
| 0cflt | 2026-11-25 19:43 |  | 5.16 → 5.16 V | clean | clean | **clean** | A10: 0CFL + the talkers (U9, U3 with a fresh U20 after the U20 incident, the VGA cable). Clean (0, 0): the talkers aren't the missing part; points to the listeners. U20 is a different chip from earlier runs. The first run A attempt (18:49, U20 backwards) received nothing and isn't counted. Start VCC 0.02 V under 0CFL's end. Run A started without a reset; run B only after a J18 reset |
| -1l | 2026-11-25 20:29 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 54 mismatches | fail: section 1 (ROMREADS): 80 mismatches | **FAIL** | A12: -1L again after the U20 incident (0CFLT + U2, U6, U18). Fails (54, 80), all page $DB. Ruled by the owner: pass/fail only; the fault is present after the incident and A10 goes on; the listeners are needed (0CFLT clean, -1L fails). Start VCC the same as 0CFLT's end (5.16). Both runs started without a reset |
| 0cflv | 2026-11-25 21:04 |  | 5.16 → 5.16 V | clean | clean | **clean** | A10: 0CFLT + U2 and U6 (the VIA and ATmega), the RTC out (= -1L without U18). Clean (0, 0): the RTC is needed with the rest (-1L, this plus U18, failed). Start VCC the same as -1L's end (5.16). Both runs started without a reset |
| -1l | 2026-11-25 21:36 |  | 5.16 → 5.16 V | fail: section 1 (ROMREADS): 158 mismatches | fail: section 1 (ROMREADS): 158 mismatches | **FAIL** | A13 step 1: U18 back in after 0CFLV (the RTC's A/B/A, third leg). Fails: the RTC is needed (-1L fail, 0CFLV clean, -1L fail). Start VCC the same as 0CFLV's end (5.16). Run A started without a reset; run B only after a J18 reset |
| 0cflr | 2026-11-25 22:12 |  | 5.16 → 5.16 V | clean | fail: the ROM sums differ between the two readings (98EE A216, then 98EE A1A8; the image's 98EE A1A8): a read fault before the first pass | **FAIL** | A13 step 2: 0CFL + U18 (base, Alliance, 1 MB cart, CF adapter and card, U21, U22, the RTC). Run A clean; run B failed on the ROM sums before the first pass ($C000-$FFFF read A216, then A1A8; every section clean): FAIL. The talkers, VIA and ATmega aren't needed; 0CFLR is the smallest failing machine. Start VCC the same as the last step's end (5.16). Run A started without a reset; run B only after a J18 reset |
| 0cfl | 2026-11-25 22:43 |  | 5.16 → 5.18 V | clean | clean | **clean** | A13: 0CFLR's A/B/A, middle leg: U18 out (= 0CFL). Clean again (0, 0). Start VCC the same as 0CFLR's end (5.16). Both runs started without a reset |
| 0cflr | 2026-11-25 23:20 |  | 5.18 → 5.18 V | clean | clean | **clean** | A13: 0CFLR's A/B/A, last leg: U18 back in after 0CFL. Clean (0, 0): the A/B/A didn't repeat 0CFLR's first fail (one ROM-sum read). Start VCC the same as 0CFL's end (5.18). Run A started without a reset; run B only after a J18 reset |
| 0cflr | 2026-11-25 23:57 |  | 5.18 → 5.18 V | fail: the ROM sums differ between the two readings (98EE A1F3, then 98EE A1A8; the image's 98EE A1A8): a read fault before the first pass | fail: section 7 (WRITE): 1 mismatches (+1) | **FAIL** | A14: 0CFLR rerun, unchanged. Run A failed on the ROM sums before the first pass (A1F3, then A1A8); run B failed in WRITE (STY $98,X stored $DB, read back $FB: D5; re-read $DB). FAIL. 0CFLR: FAIL, clean, FAIL. Start VCC the last close's end (5.18). Run A only after a J18 reset; run B started without one |
| 0cfr | 2026-11-26 00:55 |  | 5.18 → 5.18 V | fail: the ROM sums differ between the two readings (98EE A1D3, then 98EE A1A8; the image's 98EE A1A8): a read fault before the first pass (+1) | fail: section 1 (ROMREADS): 159 mismatches | **FAIL** | A15: 0CFLR without U21 and U22 (base, Alliance, 1 MB cart, CF adapter and card, U18). Fails: run A on the ROM sums (A1D3, then A1A8) and in ROMREADS, run B in ROMREADS, all page $DB. The latches aren't needed: 0CFR is the smallest failing machine. Start VCC the same as 0CFLR's end (5.18). Run A started without a reset; run B only after a J18 reset |
| 0cfrh | 2026-11-26 01:27 |  | 5.18 → 5.18 V | clean | clean | **clean** | A16 step 1: 0CFR with the Hitachi HM62256LP-70 in U7 in place of the Alliance. Clean (0, 0). Alliance pin 22 intact on removal. Start VCC the same as 0CFR's end (5.18). Run A started without a reset; run B only after a J18 reset |
| 0cfr | 2026-11-26 01:51 |  | 5.18 → 5.18 V | fail: section 1 (ROMREADS): 151 mismatches | fail: the ROM sums differ between the two readings (98EE A22F, then 98EE A205; the image's 98EE A1A8): a read fault before the first pass (+2) | **FAIL** | A16 step 2: the Alliance back after 0CFRH (pin 22 intact). Fails: run A in ROMREADS; run B on the ROM sums (A22F, then A205) and in ROMREADS, then stopped at pass 1554 by the owner's power-off for the cart swap (seen as a reset), after its failures. The Alliance is needed on the smallest machine (0CFR fail, 0CFRH clean, 0CFR fail). Start VCC the same as 0CFRH's end (5.18). Both runs started without a reset |
| 0cfr512 | 2026-11-26 02:23 |  | 5.18 → 5.18 V | fail: section 1 (ROMREADS): 1658 mismatches (+1) | fail: section 1 (ROMREADS): 553 mismatches | **FAIL** | A16 step 3: 0CFR with the 512 KB cart (CartReads-512K.crt, unchanged since its last check; U2's place empty, checked by eye) in place of the 1 MB. Fails (ROMREADS in both runs, and one PTR-ROM mismatch in run A). On the smallest machine the 1 MB cart isn't needed. Start VCC the same as 0CFR's end (5.18). Run A and run B each only after a J18 reset |
| 0cfr | 2026-11-26 02:53 |  | 5.18 → 5.18 V | fail: section 1 (ROMREADS): 102 mismatches | fail: section 1 (ROMREADS): 66 mismatches | **FAIL** | A16 step 4: the 1 MB cart back after 0CFR512. Fails (ROMREADS in both runs). Run B's first attempt never loaded (the loader refused XMODEM block 3 ten times; no summary, not counted); repeated after a J18 reset. Start VCC the same as 0CFR512's end (5.18). Run A only after a J18 reset |
| 0cfrnc | 2026-11-26 03:36 |  | 5.18 → 5.18 V | clean | fail: section 1 (ROMREADS): 1 mismatches (+2) | **FAIL** | A16 step 5: 0CFR with the CF card out of its adapter (adapter in J21). Run A clean; run B failed (ROMREADS: page $E3 read as $F3, D4; RMW: ROR $72 read back $DB as $FB, D5). FAIL: the CF card isn't needed on the smallest machine. Owner: carry on as planned (step 6, then A18). Start VCC the same as 0CFR's end (5.18). Run A started without a reset; run B only after a J18 reset |
| 0cfr | 2026-11-26 04:07 |  | 5.18 → 5.18 V | fail: the ROM sums differ between the two readings (98EE A23C, then 98EE A1A8; the image's 98EE A1A8): a read fault before the first pass (+1) | fail: section 1 (ROMREADS): 173 mismatches | **FAIL** | A16 step 6: the CF card back after 0CFRNC. Fails (run A on the ROM sums, A23C then A1A8, and in ROMREADS; run B in ROMREADS). A16 complete: on 0CFR the Alliance is needed; the 1 MB cart and the CF card aren't. Start VCC the same as 0CFRNC's end (5.18). Both runs started without a reset |
| 0cfrx | 2026-11-26 04:36 |  | 5.18 → 5.18 V | fail: section 1 (ROMREADS): 26 mismatches (+2) | fail: section 1 (ROMREADS): 4 mismatches | **FAIL** | A18: 0CFR with no cart (BIOS boots to BASIC; checker loaded through BASIC). Fails (run A: ROMREADS and RMW; run B: ROMREADS). No cart is needed on the smallest machine. ROM sums 4850 both times (the BIOS's $C000-$FFFF). Start VCC the same as 0CFR's end (5.18) |
| 0cfrxnc | 2026-11-26 05:05 |  | 5.18 → 5.18 V | fail: section 1 (ROMREADS): 1 mismatches (+2) | fail: section 2 (PTR-ROM): 1 mismatches | **FAIL** | A19 step 1: 0CFRX with the CF card out (adapter in J21); no cart. Fails (run A: ROMREADS and RMW; run B: one PTR-ROM, a pointer low byte $EF read as $FF, D4). The CF card isn't needed on the no-cart machine. Start VCC the same as 0CFRX's end (5.18) |
| 0x | 2026-11-26 05:53 |  | 5.18 → 5.18 V | clean | clean | **clean** | A19 step 2a: 0CFRXNC without U18: the base and the Alliance only (the CF adapter empty in J21, which adds no parts to the bus: its resistors and LED sit only on the CF socket's own pins). No cart. Clean (0, 0): the RTC is needed on the no-cart machine (0CFRXNC fails, 0X clean). Its A/B/A (U18 back, expect a fail) opens the next sitting. Start VCC the same as 0CFRXNC's end (5.18) |
| 0x | 2026-11-26 14:20 |  | 5.19 → 5.19 V | clean | fail: section 8 (STACK): sum FBAC, the oracle's FAAC | **FAIL** | Sitting 3 opens: 0X repeated unchanged (A19 step 2a), no cart. Run A clean; run B failed on section 8 (STACK)'s sum alone: FBAC against the oracle's FAAC (39 other seed-B runs FAAC), no mismatch records, no damaged lines. The sum's B half is up by exactly 1 with A unchanged, which fits one CLC before the B add fetched as SEC ($18 read as $38, D5 0 read as 1); not shown. FAIL: by A19's rule the base with the Alliance fails on its own, and no cart, CF card or RTC is needed. Like L2 (A9), last night's clean 0X meant only 'not seen in two runs'. BT1 holds a cell at 3.22 V (owner). Start VCC 0.01 V above last night's end (5.18). Both runs started without a reset |
| 0cfr | 2026-11-26 14:51 |  | 5.19 → 5.19 V | fail: 74 mismatches were reported before it stopped (+1) | fail: section 1 (ROMREADS): 1551 mismatches | **FAIL** | A20 step 1, the positive control on the brick: 0X + U18, the CF card and the 1 MB cart (verified: s3-try2,3,4). Fails: run A 74 mismatches by pass 238, then a crash in FLOW-ROM and a reset into the loader; run B ROMREADS 1551. The positive control holds; A20 goes on to the sweep. Start VCC 5.19 (0X's end). Both runs started without a J18 press |
| 0cfr515 | 2026-11-26 15:39 |  | 5.15 → 5.15 V | fail: the ROM sums differ between the two readings (98EE A2CF, then 98EE A1A8; the image's 98EE A1A8): a read fault before the first pass (+3) | fail: the ROM sums differ between the two readings (98EE A208, then 98EE A288; the image's 98EE A1A8): a read fault before the first pass (+1) | **FAIL** | A20 level 1 (A17 step 1), the bench supply at J19 (A20's connection note): 5.15 V at TP1-TP2, the supply's display 5.38 V at start and end. Draw 0.101 A with the loader waiting, 0.096-0.097 A through both runs (owner). Fails: run A on the ROM sums (A2CF, then A1A8) before the first pass, then ROMREADS 2 and RMW 1; run B on the ROM sums (A208, then A288), then ROMREADS 5. The supply change alone changed nothing. Run A started the old way (the loader waiting since the owner's J18 and the VCC reading); run B by A20's reset rule: J18 pressed when told, after the runner had waited 10 s with the ACE silent |
| 0cfr505 | 2026-11-26 16:11 |  | 5.05 → 5.05 V | fail: section 1 (ROMREADS): 1458 mismatches | fail: section 1 (ROMREADS): 1180 mismatches | **FAIL** | A20 level 2 (A17 step 2): 5.05 V at TP1-TP2, the supply's display 5.30 V at start and end. Draw 0.098 A with the loader waiting, 0.096-0.097 A through both runs (owner). Fails: run A ROMREADS 1458 (878 by pass 1152), run B ROMREADS 1180; ROM sums right both times. Run A started at once, with the loader running since output-on (U18's power-on reset; the wait was the trim and the messages, before A20's power-on rule); run B started at once, the loader waiting after run A, no J18 |
| 0cfr495 | 2026-11-26 16:39 |  | 4.95 → 4.94 V | clean | clean | **clean** | A20 level 3 (A17 step 3): 4.95 V at TP1-TP2 (4.94 at the end), the supply's display 5.17 V. Draw 0.094 A during run A (owner). CLEAN in both runs (0 mismatches, ROM sums right): the first clean step on 0CFR, after 15 failing runs of 15 (10 on the brick, 5 at 5.15 and 5.05 V). By A21 it means only that the fault didn't show in these two runs. Run A was the first run started by A20's power-on rule (output on when told, U18's power-on reset); run B started by J18 when told, after 10 s of silence. A22 (owner): its A/B/A, 0cfr505 again then 0cfr495 again, with every run started by power-on |
| 0cfr505 | 2026-11-26 17:11 |  | 5.05 → 5.04 V | fail: section 1 (ROMREADS): 2666 mismatches | fail: section 1 (ROMREADS): 957 mismatches | **FAIL** | A22's A/B/A, middle leg: 5.05 V again (TP1-TP2 5.05, 5.03 after run A, 5.04 at the end; the supply's display 5.28 V; draw 0.096-0.098 A). Both runs started by power-on (A20/A22: output off, the runner waiting, output on when told; U18's power-on reset). FAILS: run A ROMREADS 2666, run B ROMREADS 957. By A22's readings, fixed before these runs: the start method doesn't explain 4.95 V's clean result; the A/B/A goes on with 0cfr495 again, expecting clean |
| 0cfr495 | 2026-11-27 02:18 |  | 4.95 → 4.91 V | fail: section 1 (ROMREADS): 2 mismatches (+2) | clean | **FAIL** | Again, per A22 (0cfr505's repeat failed). Bench supply at J19. Both runs started by power-on, the runner waiting (A22). Draw 0.094-0.095 A in run A, 0.093-0.094 A in run B. Run A FAIL, 3 mismatches: ROMREADS $EBF7 pass 174 and $EB33 pass 498, both unexplained (every re-read matched the image); RMW $0062 pass 707, wrote $7F, read $FF (D7 0 read as 1). Run B clean. End: 4.91 V at TP1-TP2 with the display unchanged at 5.17 V, so the 0.04 V was lost between the supply's terminals and TP1-TP2. Ruled by the owner during run A: the first 0cfr495 clean reads as not seen in that run (A21); on to 0cfr485. |
| 0cfr485 | 2026-11-27 02:51 |  | 4.85 → 4.84 V | fail: section 1 (ROMREADS): 18 mismatches | clean | **FAIL** | A20 level 4 (A17): 4.85 V at TP1-TP2, the supply's display 5.09 V; bench supply at J19. Both runs started by power-on, the runner waiting (A22). TP1-TP2 during run A 4.83-4.85 V; draw 0.092-0.093 A in run A. Run A FAIL, ROMREADS 18 mismatches, all on page $FD (passes 158-871), a page no earlier run had missed on: 8 read $FC for $FD (D0 1 read as 0, or A8 1 read as 0: the cart's pages $FC and $FD hold their page number, so the two can't be told apart), 10 unexplained (the first and third reads matched the image). D0 read as 0 isn't new: the $FE misreads on pages $CF and $D7 (six -1C runs, three 0cfr505 runs) have it, with D4/D5 read as 1, which can't show on page $FD. Run B clean. End 4.84 V at TP1-TP2 (display not read at the end). |
| 0cfr475 | 2026-11-27 03:28 |  | 4.75 → 4.72 V | clean | clean | **clean** | A20 level 5 (A17): 4.75 V at TP1-TP2, the supply's display 4.97 V; bench supply at J19. Both runs started by power-on, the runner waiting (A22). Draw 0.091 A in run A, 0.090 A in run B. TP1-TP2 4.72 V during run B and at the end, the display steady at 4.97 V (the loss is between the supply and the board); so in run B U1, U4 and X1 ran just under their rated 4.75 V. CLEAN in both runs (0 mismatches, ROM sums right, 0 NMIs, CF ready, no damaged output). By A21: the fault didn't show in these two runs; 4.95 V's first clean step failed on its repeat. A17 for a clean level: A/B/A, 0cfr485 again (expect fail) then 0cfr475 again (expect clean), then the 5.15 V return; every run by power-on (A22). |
| 0cfr485 | 2026-11-27 04:01 |  | 4.85 → 4.83 V | fail: section 1 (ROMREADS): 206 mismatches | fail: section 1 (ROMREADS): 428 mismatches | **FAIL** | A17's A/B/A after 0cfr475's clean step, middle leg: 4.85 V again (display 5.07 V; bench supply at J19). Both runs started by power-on, the runner waiting (A22). Draw 0.092 A in both runs; TP1-TP2 4.82 V during run B, 4.83 V at the end. FAIL as expected: run A ROMREADS 206 (all on page $FD: 100 read $FC for $FD, D0 or A8 1 read as 0; 106 unexplained), run B ROMREADS 428 (of the 400 recorded, 399 on $FD, 1 on $E7). By A17: the A/B/A goes on with 0cfr475 again, expecting clean. |
| 0cfr475 | 2026-11-27 04:35 |  | 4.75 → 4.72 V | clean | clean | **clean** | A17's A/B/A, last leg: 4.75 V again (display 4.98 V; bench supply at J19). Both runs started by power-on, the runner waiting (A22). Draw 0.090 A in both runs; TP1-TP2 4.74 V during run A, 4.71 V during run B, 4.72 V at the end with the output on (inside the 0.05 V rule). U1, U4 and X1 ran 0.01-0.04 V under their rated 4.75 V. CLEAN in both runs (0 mismatches, ROM sums right, 0 NMIs, no damaged output). A17's A/B/A holds: 4.75 V clean, 4.85 V fail (twice), 4.75 V clean. By A21 a clean run means only that the fault didn't show in it. Next per A17: 0cfr515, the return (expect a fail). |
| 0cfr515 | 2026-11-27 05:06 |  | 5.15 → 5.12 V | clean | clean | **clean** | A17 step 6, the return: 5.15 V again (display 5.37 V; bench supply at J19). Both runs started by power-on, the runner waiting (A22). Draw 0.096 A in run A; TP1-TP2 5.13 V during run A, 5.14 V during run B, 5.12 V at the end. CLEAN in both runs (0 mismatches, ROM sums right, 0 NMIs, no damaged output). By A17's reading, fixed before the sweep: the machine changed during the sweep; stop and evaluate. By A21 two clean runs can't tell that from 'not seen in these runs'. Owner, 2026-11-27: A23's positive control, 0cfr505 again. |
| 0cfr505 | 2026-11-27 05:45 |  | 5.05 → 5.03 V | fail: section 1 (ROMREADS): 5 mismatches | fail: section 1 (ROMREADS): 119 mismatches (+2) | **FAIL** | A23's positive control after the clean return: 5.05 V again (display 5.27 V; bench supply at J19). Both runs started by power-on, the runner waiting (A22). Draw 0.095 A in run A; TP1-TP2 5.01 V during run A, 5.02 V at the start of run B, 5.03 V at the end. The owner states nothing on the bench was moved or changed during the sweep. FAIL in both runs: run A ROMREADS 5 (3 on $D7, 2 on $EB; the page-by-level prediction failed), run B ROMREADS 119 (all on $D7) and RMW 1 (zero page, $DF read as $FF, D5). By A23's readings: the machine still fails; the return's clean pair reads as not seen in those runs; the sweep is closed. |

**Erratum, 2026-11-27 (after A24), from the whole-record review (`logs/reviews/whole-2026-11-27/REPORT.md`, F4):** the
`0cfr485` row of 02:51 says D0 read as 0 "isn't new" because the `$FE` misreads on pages `$CF` and `$D7` have it. That
is wrong. The cart fills page `$FF` with `$FE` (250 of its 256 bytes), so a `$FE` read on page `$CF` or `$D7` is the
pointer byte read as `$FF`: D4 and D5 (or D3 and D5) read as 1. The 298 misreads on page `$FD`, in the 4.85 V runs, are
the only 1-read-as-0 misreads in the build-up. The row itself stays as written.
