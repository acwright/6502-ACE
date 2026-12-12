#!/usr/bin/env python3
"""Which byte values the Alliance RAM misread, run by run, from the logs in Bench/logs/.

The paper review of 2026-12-12 (Bench/ALLIANCE-RAM.md) rests on these tables. Run from anywhere:

    python3 Bench/tools/review/pages.py            both tables
    python3 Bench/tools/review/pages.py --times    the build-up runs' misses over time as well

Table 1 reads every `romreads` log (`C pp nnnn` lines: misses on page pp). Table 2 reads every run of the
build-up's checker (`R 01 pass address first 00 third 00 B1` records of its ROMREADS section; at most 400 a
run are kept) and its other sections' records. A page's number is the byte the pointer's high byte held, so a
miss on page `$DB` is a read of `$DB` from RAM that came back wrong. `>FB` is what came back; `>cmp` is a miss
on the second read of the pair, whose value isn't kept.

Table 1 also lists the KIM's `romreads` runs of 2026-11-10 when AC6502-KIM is beside this repository.
"""
import collections, glob, os, re, sys

LOGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'logs')
KIM_LOGS = os.path.join(LOGS, '..', '..', '..', 'AC6502-KIM', 'Bench', 'logs')


def text(path):
    return open(path, errors='replace').read().replace('\r', '\n')


def romreads():
    print('Table 1: romreads runs with any miss (every other romreads log has none)\n')
    paths = [(LOGS, p) for p in sorted(glob.glob(os.path.join(LOGS, '**', '*.txt'), recursive=True))]
    paths += [(KIM_LOGS, p) for p in sorted(glob.glob(os.path.join(KIM_LOGS, '**', '*.txt'), recursive=True))]
    for root, path in paths:
        name = os.path.basename(path)
        if 'romreads' not in name and 'alliance-patch' not in path and 'SCOPE_' not in name:
            continue
        t = text(path)
        pages = re.findall(r'^C ([0-9A-F]{2}) ([0-9A-F]{4})$', t, re.M)
        if not pages or 'ROM (ZP),Y' not in t:
            continue
        total = sum(int(n, 16) for _, n in pages)
        where = os.path.relpath(path, root)
        print(f'  {total:5d}  ' + ' '.join(f'${p}:{int(n, 16)}' for p, n in pages) + f'   {where}')
    print()


def buildup(times):
    print('Table 2: the build-up, every run (start, step, ROMREADS misses, by page, and other sections\' records)\n')
    root = os.path.join(LOGS, '2026-11-24-buildup')
    runs = [d for d in os.listdir(root) if d.startswith('step') and os.path.isfile(os.path.join(root, d, 'raw.txt'))]
    for d in sorted(runs, key=lambda s: s.split('-2026-')[1]):
        t = text(os.path.join(root, d, 'raw.txt'))
        fails = dict((int(s, 16), int(n, 16)) for s, n in re.findall(r'^C ([0-9A-F]{2}) [0-9A-F]{8} ([0-9A-F]{8}) ', t, re.M))
        pages, other, passes = collections.Counter(), [], []
        for sec, pas, addr, v1, v2, v3 in re.findall(
                r'R ([0-9A-F]{2}) ([0-9A-F]{4}) ([0-9A-F]{4}) ([0-9A-F]{2}) ([0-9A-F]{2}) ([0-9A-F]{2}) ', t):
            if sec == '01':
                pages[(addr[:2], 'cmp' if v1 == v3 else v1)] += 1
                passes.append(int(pas, 16))
            else:
                other.append(f'section {int(sec, 16)} ${addr}: read ${v1} for ${v2}')
        ended = '!' in t.split('T ')[-1] if 'T ' in t else False
        when, step = d.split('-2026-')[1][:14], d.split('-2026-')[0][4:]
        line = f'  {when}  {step:9s} ROMREADS {fails.get(1, 0):5d}'
        if not ended:
            line += '  (no end mark)'
        if pages:
            line += '   ' + ' '.join(f'${p}>{k}:{n}' for (p, k), n in sorted(pages.items()))
        if other:
            line += '   | ' + '; '.join(other)
        print(line)
        if times and len(passes) >= 60:
            last = passes[-1] if len(passes) >= 400 else 2048
            per = collections.Counter(passes)
            counts = [per.get(i, 0) for i in range(1, last + 1)]
            mean = sum(counts) / len(counts)
            var = sum((c - mean) ** 2 for c in counts) / len(counts)
            step16 = max(1, last // 16)
            bins = [sum(counts[i:i + step16]) for i in range(0, len(counts), step16)][:16]
            print(f'      over {last} passes: variance/mean of misses a pass {var / mean:.2f}; in 16 equal parts {bins}')
    print()


if __name__ == '__main__':
    romreads()
    buildup('--times' in sys.argv)
