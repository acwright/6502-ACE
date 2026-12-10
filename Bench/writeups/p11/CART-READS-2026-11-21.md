> **Moved 2026-11-28.** This session's record is now in AC6502-ACE `Bench/`: `LOG.md` (2026-11-21), its logs in `logs/2026-11-21-cart-reads/`, and what it found in `ALLIANCE-RAM.md` and AC6502-VCS `Bench/FLASH-CART-READS.md`.

# CART-READS, 2026-11-21: the 1 MB cart is cleared; the ACE's RAM is the weak point

**One bench session on the owner's ACE (2026-11-21, 10:31–11:07 UTC), asked by the owner before ordering the JLCPCB
1 MB cart:** why does the hand-built 1 MB Flash Cart misread in the ACE and not in the KIM? Answered. The fault needs
three things at once: **the Alliance AS6C62256 RAM in U7, a CF card in the adapter, and the 1 MB cart.** Take away any
one and the reads are clean. The cart is not faulty. The JLCPCB cart is no longer needed to tell build from design.

Earlier work: [`CART-READS.md`](CART-READS.md), [`CART-CLEAN.md`](CART-CLEAN.md), [`P11-RESULTS.md`](P11-RESULTS.md)
(*The Flash Cart's `$FF` reads: parked*).

## The setup

The ACE Board Rev 1.0 with the RAM Patch 1.1, the `/INT` diode, the 74HCT00 in U14, and since 2026-11-21 the build
notes' change 8 (the SID on J1's clock) and the P15 controller firmware (AC6502-ACE `30dd4b9`). J1 at **1 MHz**, BIOS 2.x,
the PICOVDP, SW69-6 open (the VIA off), VGA unplugged, as P11 ran it. The hand-built 1 MB cart in J17 with the loader
image `CartReads-1M.crt` (crc32 `c39505a9`, verified on the Flash Helper first). Each run is `step4d` through
`cart-reads/daemon.mjs`: 16 passes, about 75 s, the same program and counts as P11's. A run is **failing** at 50 or
more and **clean** at 0. At the owner's ruling, one run per state, with a second only to confirm a 0.

## Results

| # | Setup (1 MB cart, 1 MHz, 74HCT00 in U14) | Failures | Log (`cart-reads/logs/step4d-2026-11-21T…`) |
|---|---|---|---|
| 1 | Full ACE, Promaster 128 MB CF card, Alliance AS6C62256 (2303) in U7 | **2,271** | `10-32-15-…baseline_1M_1MHz_run01` |
| — | (A second baseline run stopped at pass 8, ~1,330, when the ACE was powered off early) | — | in `daemon-2026-11-21T10-31-12.raw` |
| 2 | ARMSID (U9) out | **1,467** | `10-35-59-…S1_noARMSID_run01` |
| 3 | ARMSID, CF card and adapter out | **0** | `10-37-39-…S2_noARMSID_noCF` |
| 4 | The same, from a fresh power-on | **0** | `10-39-55-…S2_confirm_noARMSID_noCF` |
| 5 | Adapter back in, no card | **0** | `10-41-50-…adapter_in_no_card_noARMSID` |
| 6 | Promaster card back in (the A/B/A) | **1,415** | `10-43-28-…card_back_in_noARMSID` |
| 7 | ARMSID back in, no card | **0** | `10-45-31-…ARMSID_in_adapter_no_card` |
| 8 | Full ACE, **SanDisk Ultra II 2 GB** (card 1) | **2,865** | `10-47-18-…full_ACE_SanDisk_UltraII_2GB_no1` |
| 9 | Full ACE, SanDisk, **Hitachi HM62256LP-70 in U7** | **0** | `10-52-19-…full_ACE_SanDisk1_Hitachi_U7` |
| 10 | The same, from a fresh power-on | **0** | `10-54-55-…Hitachi_U7_confirm` |
| 11 | Alliance back in U7 (the A/B/A) | **668** | `10-56-44-…Alliance_back_U7` |
| 12 | Alliance in U7, **100 pF from D5 to GND at J18** (pin 27 to pin 1) | **1,628** | `11-05-35-…Alliance_U7_100pF_D5` |

Every failing run had P11's signature: the pointer byte `$CF` read as `$EF` or `$FF`, `$D7` as `$F7`, so D5 (and now
and then D4) latched as 1. The empty-window checks stayed at 0 throughout. A 100 nF fitted by mistake before run 12
stopped the ACE from starting at all (expected: far too much for the bus to drive); the 100 pF then ran normally.

## What it shows

- **The CF card, not the adapter, is one of the three** (runs 3–7), and it isn't one card: a 2 GB SanDisk fails as
  the old 128 MB Promaster does (run 8). On 2026-11-10 taking the card out moved the failures rather than stopping
  them; today, with the 74HCT00 in U14, it stops them.
- **The RAM is another** (runs 8–11, A/B/A): with the Hitachi in U7 the full ACE, CF card in, reads the 1 MB cart
  cleanly; with the Alliance back it fails. It's P11's 2 MHz mechanism, the RAM letting go of the bus early at the
  end of the pointer read, showing at 1 MHz once the bus carries a CF card and the 1 MB cart.
- **The 1 MB cart is the third**, and is cleared as a build fault: it reads cleanly in the full ACE with the Hitachi,
  in the ACE with no CF card, in the KIM (which has no CF card: that is why the KIM passed), and byte for byte on the
  Helper. A factory-built 1 MB cart adds the same two flash chips to the bus, so in a BOM-built ACE with a CF card it
  would most likely fail the same way. With the 512 KB cart the same ACE reads clean (P11), but with less margin.
- **A capacitor on D5 at the BUS connector doesn't help** (run 12). Whatever happens at the latch isn't held off by
  100 pF that far from the CPU; this rules out the cheapest board fix, not the mechanism.

## The fix, tried the same evening (11:18–11:27 UTC)

The RAM's `/OE` (U7 pin 22) is `RB`, U14's NAND of `RWB` and `PHI2`, so the RAM stops driving a gate delay after
`PHI2` falls. U14 already makes an inverted `RWB` (pin 6). With the Alliance's pin 22 bent out of its socket and held
by a clip lead on U14 pin 6, the RAM drives through the end of every read and lets go only when `RWB` falls or `A15`
deselects it.

| # | Setup | Failures | Log (`cart-reads/logs/step4d-2026-11-21T…`) |
|---|---|---|---|
| — | **Void:** the clip on U14 pin 6, but the Promaster in and IO6 closed (the VIA on), so not the failing setup; its `$97xx` "empty" reads were the VIA's registers | — | `11-18-57-VOID_P18_OE_invRWB_but_Promaster_and_IO6_closed` |
| 13 | **Alliance in U7, its `/OE` on U14 pin 6**, Promaster CF card, IO6 open, the 1 MB cart: run 1's setup, which gave 2,271 | **0**, every check, the empty windows included | `11-25-30-…P18_OE_on_U14pin6_Promaster_IO6open` |

One run, no A/B/A: holding the clip by hand for each run was hard, and the owner judged the as-built case already
shown (runs 1, 6, 8, 11, 12). The empty-window reads still return the pointer byte, so the change leaves open-bus
behaviour as it was.

**Every repository's BOM orders the Alliance AS6C62256-55PCN** (ACE U7, KIM Board U2, VCS Main Board U2, COB Memory
Card U3), and the Hitachi HM62256LP-70 is out of production. So this is a design fix for the boards, not a parts swap:
`PLAN.md` P18.
