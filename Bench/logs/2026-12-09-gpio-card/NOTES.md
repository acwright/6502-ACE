# The GPIO Card's 65C22 on the ACE: notes

The session's entry is in [`../../LOG.md`](../../LOG.md). `via.mjs` loads 6502-DEV's `dev-via.prg` once over XMODEM
and starts it with `SYS 2060` as many times as asked, reading its results block (`$08CB`–`$08DF`) with `PEEK` after
each run. `runs.jsonl` has one line a run; its run numbers start again at 1 for each setup:

| Lines | Times (UTC) | Setup |
|---|---|---|
| 1–12 | 2026-12-09 06:26:41 to 06:27:12 | (a) the card in J17, the ACE's card slot |
| 13–24 | 2026-12-09 06:31:25 to 06:31:56 | (b) the card on the Backplane, on a ribbon from J18 |
| 25–36 | 2026-12-09 06:35:23 to 06:35:49 | (c) the ACE's own VIA, U2, with `ace-via.prg` (`"prg"` in each line) |

Every run in all three: `done` `$A5`, 80 passes, 0 read back wrong, 0 timer pairs not 8 (the last 8), IFR `$40`,
about 1.68 s from `SYS` to `OK` (1.23 s for `ace-via`, which has two registers fewer).

`ace-via.asm` is `dev-via.asm` (6502-DEV `5fd7f47`) with the DDRB and DDRA write-and-compare and the closing
`stz VIA_DDRA`/`stz VIA_DDRB` taken out, so U2's port pins stay inputs while the keyboard encoders drive them. Build it
with `cl65 -t none -C Tools/bench/lib/prg.cfg --asm-include-dir Tools/bench/lib -Ln ace-via.lbl -o ace-via.prg
ace-via.asm`; `via.mjs --prg FILE.prg` reads the results address from the `.lbl` beside it.

What it answers: on the DEV (6502-DEV `Bench/logs/2026-12-08-dbc-sitting1/NOTES.md`, step 1.5) the same card and
program counted every timer pair 9 on this Backplane, on the ribbon from the DEV Board's J5, and 8 in the DEV Board's
own slot (J4). Here the ACE's 65C02 drives the same card through the same Backplane and counts 8 every time.
