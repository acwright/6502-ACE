#!/usr/bin/env python3
"""gen.py: writes ramrig.S, the RAMRIG firmware, for one build (RAMRIG.md, *The firmware*). Author: A.C. Wright.

    python3 gen.py --build normal|inject|fixed|alternate --out build/<build>/ramrig.S

The replay is hand-scheduled AVR code, generated here from a description of each stretch of the 6502's bus. One bus
cycle is eight clocks, and each clock is a slot:

    slot 0  out PORTB   PHI2 low, RWB for the new cycle
    slot 1  out PORTA   A0-A7
    slot 2  out PORTC   A8-A15 (A15 is the RAM's /CE)
    slot 3  spare; after a cycle the Mega drove, out DDRF,$00 releases the data port here: RB and WB can't fall
            before slot 4's out takes effect, one clock later
    slot 4  out PORTB   PHI2 high, so RB (or WB) falls through the 74HC00
    slot 5  spare; out DDRF,$FF here when the Mega drives (PORTF holds the value already). On the page byte's
            ROM read the drive is guarded (sbrc, then out DDRF at slot 6), since a page below $80 selects the RAM
    slot 6  spare
    slot 7  spare; in PINF here on the checked reads

An `out` takes effect at the end of its clock; `in PINF` reads the pins latched half a clock before it (ATmega2560
datasheet, *Reading the Pin Value*, p. 69-70). gen.py places the fixed instructions, loads address bytes that no
constant register holds into a spare register at the latest free slot, then fills the remaining slots with the
bookkeeping, in order, and stops if it doesn't fit. Every slot left over is a nop, so each path through the code takes
exactly eight clocks a bus cycle. Every timed instruction carries a comment `SEG cN sK` (segment, cycle, slot);
rigcheck.py checks the interpreter executes each one at that slot.
"""
import argparse, copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import busmodel  # noqa: E402

VERSION = '1.0'

# ==== The registers ====================================================================================================
REG = {
    'K00': 'r0', 'KFF': 'r1', 'K02': 'r2', 'KBF': 'r3', 'KA': 'r4', 'K3B': 'r5', 'K3C': 'r6',
    'K13': 'r7', 'K14': 'r8', 'K15': 'r9', 'K16': 'r10', 'K17': 'r11', 'K18': 'r12', 'K19': 'r13', 'K1A': 'r14',
    'BB': 'r15', 'BLR': 'r16', 'BHR': 'r17', 'YR': 'r18', 'PR': 'r19', 'RR': 'r20', 'VR': 'r21', 'TR': 'r22',
    'S3B': 'r23', 'S3C': 'r24', 'K1B': 'r25', 'XL': 'r26', 'XH': 'r27', 'YL': 'r28', 'YH': 'r29', 'ZL': 'r30',
    'ZH': 'r31',
}
ROLE = {
    'K00': 'the constant $00', 'KFF': 'the constant $FF', 'K02': '$02', 'KBF': '$BF',
    'KA': '$11 at the top of a Read iteration, $12 from its slot 3 until cycle 6', 'K3B': '$3B', 'K3C': '$3C',
    'K13': '$13', 'K14': '$14 (the MissWait count in the miss paths)', 'K15': '$15', 'K16': '$16', 'K17': '$17',
    'K18': '$18', 'K19': '$19', 'K1A': '$1A', 'BB': 'the $3B read, then b + y (the low address byte of cycle 5)',
    'BLR': 'PORTB for PHI2 low, RWB high (with PA0 and the LED)', 'BHR': 'PORTB for PHI2 high, RWB high',
    'YR': "the 6502's Y", 'PR': "the 6502's X: the page", 'RR': 'the $3C read', 'VR': "cycle 5's byte (v)",
    'TR': 'scratch', 'S3B': 'sticky: bits seen wrong in $3B reads', 'S3C': 'sticky: bits seen wrong in $3C reads',
    'K1B': '$1B in the Read loop; an address register elsewhere', 'XL': 'X: the log ring pointer', 'XH': '',
    'YL': "Y: the H3B carry queue's tail", 'YH': '', 'ZL': 'Z: scratch', 'ZH': '',
}
CONST = {'K00': 0x00, 'KFF': 0xFF, 'K02': 0x02, 'KBF': 0xBF, 'KA': 0x11, 'K3B': 0x3B, 'K3C': 0x3C, 'K13': 0x13,
         'K14': 0x14, 'K15': 0x15, 'K16': 0x16, 'K17': 0x17, 'K18': 0x18, 'K19': 0x19, 'K1A': 0x1A, 'K1B': 0x1B}
UPPER = {n for n, rr in REG.items() if int(rr[1:]) >= 16}

# PORTB: PB0 PHI2, PB1 RWB, PB2 PA0's stand-in, PB7 the LED (RAMRIG.md, *The wiring*).
PB_PHI2, PB_RWB, PB_PA0, PB_LED = 0x01, 0x02, 0x04, 0x80
DDRB_OUT = PB_PHI2 | PB_RWB | PB_PA0 | PB_LED

# ==== SRAM and the I/O registers used as storage =======================================================================
V = dict(
    ORB=0x0200,       # the VIA's ORB as the 6502 sees it (the J9 record), $FF at reset
    INJBIT=0x0203,    # inject: the bit the next injection flips, $20 then $01 by turns
    PASSES=0x0204,    # 4: passes completed, as of the last status line
    LOST=0x0208,      # 4: marked log entries overwritten before a pause counted them
    PAUSEUS=0x020C,   # 2: the last pause's length, microseconds
    LAST3B=0x0210,    # 4: wrong $3B reads as of the last line
    LAST3C=0x0214,    # 4: wrong $3C reads as of the last line
    LASTX=0x0218,     # 2: the log pointer at the last line
    T1=0x021A,        # 2: Timer1 at the pause's start
    LINES=0x021C,     # 4: status lines sent
    REASON=0x0220,    # 'T' the minute, 'Q' a request, 'D' a dump request
    FOUND=0x0222,     # 2: marked entries this pause found
    TOT3B=0x0224,     # 4: wrong $3B reads
    TOT3C=0x0228,     # 4: wrong $3C reads
    NEW=0x022C,       # 4: wrong reads since the last line
    SUMS=0x0230,      # 64: per-bit counts, 8 x 4 bytes for $3B then 8 x 4 for $3C
    NUM=0x0270,       # 6: the number to print
    CHK=0x0278,       # 6: reads checked
    SAVEX=0x027E,     # 2: the log pointer, saved at the pause's start
    TXW=0x0282,       # the transmit ring's write index
    TXR=0x0283,       # and its read index
)
TXPAGE = 0x0C               # the transmit ring, $0C00-$0CFF
H3B, H3C = 0x0300, 0x0700   # 4 planes each (bytes 0, 1, 2, 3 of each count), indexed by the wrong bits
QPAGE = 0x0B                # the H3B carry queue, $0B00-$0BFF; head in GPIOR1, tail in YL
LOG, LOGEND = 0x1000, 0x2000
RAMEND = 0x21FF
IO = {'GPIOR0': 0x1E, 'EECR': 0x1F, 'EEDR': 0x20, 'EEARL': 0x21, 'TCNT0': 0x26, 'OCR0A': 0x27, 'OCR0B': 0x28,
      'GPIOR1': 0x2A, 'GPIOR2': 0x2B}
F_DUE, F_INJ = 7, 6         # GPIOR0 bits: a status line is due at the pass end; this pass injects
PASSES_PER_LINE = 464       # 464 passes x 258,768 cycles x 500 ns = 60.04 s
INJ_EVERY = 80              # inject: one injection every 80 passes, 10.4 s
INJ_PAGE = 0xD7             # inject: the injected read is page $D7's first ($D7/Y $00)
PASS_CYCLES = 258768
UNROLL = 2                  # MissWait's passes unrolled in each miss path, for its bookkeeping's room
# The dump's pace: after each RL line, the transmit ring is emptied and then this many 4-clock loops (1 ms) pass. At
# full speed a long dump lost whole 128-byte blocks between the Mega's 16U2 and the Mac (bench, 2026-11-28; owner's
# ruling to pace it). Only the dump waits; the status lines and the replay are unchanged.
DUMP_GAP_LOOPS = 4000

# ==== Instructions =====================================================================================================
C, Zf, N, Vf, S, H, T = 1, 2, 4, 8, 16, 32, 64
ARITH = C | Zf | N | Vf | S | H
LOGIC = Zf | N | Vf | S
INCF = Zf | N | Vf | S


class Ins:
    """One instruction: its text, clocks, words, and what it reads and writes (registers by name, flags by mask)."""

    def __init__(self, text, clocks=1, words=1, rd=(), wr=(), fr=0, fw=0, branch=None):
        self.text, self.clocks, self.words = text, clocks, words
        self.rd, self.wr, self.fr, self.fw = set(rd), set(wr), fr, fw
        self.branch = branch      # (kind, label): 'b' a conditional branch (1/2 clocks), 'j' rjmp
        self.comment = ''
        self.chain = 'fix'        # which job it belongs to ('fix' for the fixed instructions)
        self.allow = set()        # chains whose register or flag values this instruction may consume

    def __repr__(self):
        return self.text


def rn(n):
    return REG.get(n, n)


def ioa(p):
    return f'_SFR_IO_ADDR({p})'


def out(port, reg): return Ins(f'out {ioa(port)}, {rn(reg)}', rd=[reg])
def inp(reg, port): return Ins(f'in {rn(reg)}, {ioa(port)}', wr=[reg])
def mov(d, s_): return Ins(f'mov {rn(d)}, {rn(s_)}', rd=[s_], wr=[d])


def ldi(reg, k):
    assert reg in UPPER, reg
    return Ins(f'ldi {rn(reg)}, 0x{k & 0xFF:02X}', wr=[reg])


def alu(op, d, s_, fr=0, fw=ARITH):
    return Ins(f'{op} {rn(d)}, {rn(s_)}', rd=[d, s_], wr=[d], fr=fr, fw=fw)


def add(d, s_): return alu('add', d, s_)
def adc(d, s_): return alu('adc', d, s_, C)
def sub(d, s_): return alu('sub', d, s_)
def sbc(d, s_): return alu('sbc', d, s_, C)
def and_(d, s_): return alu('and', d, s_, 0, LOGIC)
def or_(d, s_): return alu('or', d, s_, 0, LOGIC)
def eor(d, s_): return alu('eor', d, s_, 0, LOGIC)
def cp(a, b): return Ins(f'cp {rn(a)}, {rn(b)}', rd=[a, b], fw=ARITH)
def cpc(a, b): return Ins(f'cpc {rn(a)}, {rn(b)}', rd=[a, b], fr=C | Zf, fw=ARITH)


def imm(op, d, k, fr=0, fw=ARITH):
    assert d in UPPER, d
    return Ins(f'{op} {rn(d)}, 0x{k & 0xFF:02X}', rd=[d], wr=[] if op == 'cpi' else [d], fr=fr, fw=fw)


def subi(d, k): return imm('subi', d, k)
def sbci(d, k): return imm('sbci', d, k, C)
def andi(d, k): return imm('andi', d, k, 0, LOGIC)
def ori(d, k): return imm('ori', d, k, 0, LOGIC)
def cpi(d, k): return imm('cpi', d, k)
def inc(d): return Ins(f'inc {rn(d)}', rd=[d], wr=[d], fw=INCF)
def dec(d): return Ins(f'dec {rn(d)}', rd=[d], wr=[d], fw=INCF)
def com(d): return Ins(f'com {rn(d)}', rd=[d], wr=[d], fw=C | LOGIC)
def clr(d): return Ins(f'clr {rn(d)}', wr=[d], fw=LOGIC)
def nop(): return Ins('nop')
def bst(d, b): return Ins(f'bst {rn(d)}, {b}', rd=[d], fw=T)
def bld(d, b): return Ins(f'bld {rn(d)}, {b}', rd=[d], wr=[d], fr=T)


PTRS = {'X': ('XL', 'XH'), 'Y': ('YL', 'YH'), 'Z': ('ZL', 'ZH')}


def ld(d, p):
    regs = PTRS[p.strip('+-')]
    return Ins(f'ld {rn(d)}, {p}', 2, rd=regs, wr=[d] + (list(regs) if '+' in p else []))


def st(p, s_):
    regs = PTRS[p.strip('+-')]
    return Ins(f'st {p}, {rn(s_)}', 2, rd=list(regs) + [s_], wr=list(regs) if '+' in p else [])


def lds(d, a): return Ins(f'lds {rn(d)}, 0x{a:04X}', 2, 2, wr=[d])
def sts(a, s_): return Ins(f'sts 0x{a:04X}, {rn(s_)}', 2, 2, rd=[s_])
def sbiw(d, k): return Ins(f'sbiw {rn(d)}, {k}', 2, rd=[d, 'ZH'], wr=[d, 'ZH'], fw=ARITH)


def pair(skip, nxt):
    """A skip instruction and the one-word, one-clock instruction it may skip: two clocks either way."""
    assert nxt.clocks == 1 and nxt.words == 1
    i = Ins(f'{skip.text}\n\t{nxt.text}', 2, 2, rd=skip.rd | nxt.rd, wr=nxt.wr, fr=skip.fr | nxt.fr, fw=nxt.fw)
    i.parts = (skip, nxt)
    return i


def sbrc(d, b): return Ins(f'sbrc {rn(d)}, {b}', rd=[d])
def sbrs(d, b): return Ins(f'sbrs {rn(d)}, {b}', rd=[d])
def sbis(port, b): return Ins(f'sbis {ioa(port)}, {b}')
def sbic(port, b): return Ins(f'sbic {ioa(port)}, {b}')
def cpse(a, b): return Ins(f'cpse {rn(a)}, {rn(b)}', rd=[a, b])
def br(cond, label, fr=Zf, after=None):
    i = Ins(f'{cond} {label}', 1, branch=('b', label), fr=fr)
    i.after = after             # the instruction whose flags it must see (checked by check_chains)
    return i
def rjmp(label): return Ins(f'rjmp {label}', 2, branch=('j', label))


def chain(ops, name, allow=()):
    for o in ops:
        o.chain = name
        o.allow |= set(allow)
    return ops


def resources(o, kind):
    """What an instruction reads or writes, for ordering: registers, flags, memory, and the I/O storage registers."""
    regs = set(o.rd if kind == 'r' else o.wr)
    fl = o.fr if kind == 'r' else o.fw
    out_ = set(regs) | {f'flag{f}' for f in (C, Zf, N, Vf, S, H, T) if fl & f}
    txt = o.text
    mn = txt.split()[0]
    if mn in ('ld', 'st', 'ldd', 'std', 'push', 'pop'):
        # The log (X), the carry queue (Y) and the histograms (Z) are separate regions.
        ptr = next((p for p in ('X', 'Y', 'Z') if f' {p}' in txt or f'{p}+' in txt or f', {p}' in txt), 'abs')
        out_.add(f'mem:{ptr}')
    elif mn in ('lds', 'sts'):
        out_.add('mem:abs')                     # the variables
    for p in IO:
        if f'({p})' in txt:
            out_.add(f'io:{p}')
    if '(SREG)' in txt and kind == 'r':
        bits = getattr(o, 'sreg_bits', C | Zf | N | Vf | S | H | T)
        out_ |= {f'flag{f}' for f in (C, Zf, N, Vf, S, H, T) if bits & f}
    if kind == 'r':
        out_ -= {('live', x) for x in getattr(o, 'live', ())}
    return out_


# ==== Segments =========================================================================================================
class Seg:
    """A stretch of straight-line, slot-scheduled code. Slots are numbered 8*cycle + slot; the cycle numbers follow
    the 6502 path the segment belongs to (a Read iteration's opcode fetch at $0211 is cycle 0). `start` is the slot
    execution enters at, `end` the slot after the last."""

    def __init__(self, name, start=0, pool=()):
        self.name = name
        self.start = start
        self.end = start
        self.at = {}
        self.busy = {}
        self.labels = {}
        self.notes = {}
        self.bus = {}
        self.pool = list(pool)
        self.reserved = set()
        self.inserts = {}
        self.leftover = {}
        self.raw_tail = []        # lines emitted after the last slot (untimed tails, such as the pause's entry)

    def free(self, s, n=1):
        if s < self.start:
            return False
        return all(k not in self.busy and k not in self.reserved and k // 8 == s // 8 for k in range(s, s + n))

    def put(self, s, ins, comment=None):
        if not self.free(s, ins.clocks):
            other = self.at.get(self.busy.get(s, -1))
            raise ValueError(f'{self.name}: slot c{s // 8} s{s % 8} is taken by {other} (wanted for {ins})')
        self.at[s] = ins
        for k in range(s, s + ins.clocks):
            self.busy[k] = s
        self.end = max(self.end, s + ins.clocks)
        if comment:
            ins.comment = comment
        return ins

    def label(self, name, s):
        self.labels.setdefault(s, []).append(name)

    def cycle(self, c, lo, hi, blo='BLR', bhi='BHR', note='', addr=None, rw='R', who='RAM'):
        """The fixed outs of cycle c. lo/hi: a register, or a value for resolve_addresses to load."""
        self.notes[c] = note
        self.bus[c] = dict(addr=addr, rw=rw, who=who, note=note)
        b = 8 * c
        if b >= self.start:
            self.put(b, out('PORTB', blo))
        if b + 1 >= self.start:
            self.put(b + 1, out('PORTA', lo) if isinstance(lo, str) else Ins(f'@PORTA {lo}'))
        if b + 2 >= self.start:
            self.put(b + 2, out('PORTC', hi) if isinstance(hi, str) else Ins(f'@PORTC {hi}'))
        if b + 4 >= self.start:
            self.put(b + 4, out('PORTB', bhi))

    def resolve_addresses(self, env):
        """Replace each @PORTx placeholder with a register holding the value: a constant register, or a pool register
        loaded by an ldi at the first free slot after the pool register's last use."""
        held = dict(env)
        last = {p: self.start - 1 for p in self.pool}
        for s in sorted(self.at):
            ins = self.at[s]
            if ins.text.startswith('@'):
                port, v = ins.text[1:].split()
                v = int(v)
                reg = next((k for k, x in held.items() if x == v), None)
                if reg is None:
                    for p in sorted(self.pool, key=lambda p: last[p]):
                        t = next((t for t in range(last[p] + 1, s) if self.free(t)), None)
                        if t is not None:
                            self.put(t, ldi(p, v), f'address ${v:02X}')
                            held[p] = v
                            reg = p
                            break
                if reg is None:
                    raise ValueError(f'{self.name}: no free slot to load the address byte ${v:02X} for c{s // 8}')
                self.at[s] = out(port, reg)
                last[reg] = s
                continue
            for w in ins.wr:
                if not ins.text.startswith('ldi') or w not in self.pool:
                    held.pop(w, None)
            for p in self.pool:
                if p in ins.rd or p in ins.wr:
                    last[p] = s
                    if p in ins.wr:
                        if ins.text.startswith('ldi'):
                            held[p] = int(ins.text.split(',')[1], 16)
                        else:
                            held.pop(p, None)

    def schedule(self, ops, first=None, last=None, why=''):
        """Place a job's ops into free slots in [first, last), out of order where they don't depend on each other
        (registers, flags, memory and I/O in program order). Each op must also respect the fixed instructions: an
        input it reads must be read before a fixed op overwrites it; a register it writes must not be one a fixed op
        is about to read; a flag it relies on must not be overwritten by a fixed op in between. Returns the ops that
        didn't fit, in order."""
        first = self.start if first is None else first
        last = self.end if last is None else last
        ops = list(ops)
        n = len(ops)
        res_r = [resources(o, 'r') for o in ops]
        res_w = [resources(o, 'w') for o in ops]
        preds = [set() for _ in ops]
        lw, rs = {}, {}
        isflag = lambda x: str(x).startswith('flag')
        for i in range(n):
            for x in res_r[i]:
                if x in lw:
                    preds[i].add(lw[x])
            for x in res_w[i]:
                if isflag(x):
                    continue
                if x in lw:
                    preds[i].add(lw[x])
                preds[i] |= set(rs.get(x, ()))
            for x in res_r[i]:
                rs.setdefault(x, []).append(i)
            for x in res_w[i]:
                lw[x] = i
                rs[x] = []
        # Flags: only a write something reads is ordered. A live chain (a writer and the readers that follow it)
        # keeps every other writer of that flag outside it.
        for f in {x for i in range(n) for x in res_w[i] | res_r[i] if isflag(x)}:
            writers = [i for i in range(n) if f in res_w[i]]
            chains = []
            for w in writers:
                nxt = next((j for j in writers if j > w), n)
                cons = [j for j in range(w + 1, nxt) if f in res_r[j]]
                if cons:
                    chains.append((w, cons[-1]))
            for (p_, c_) in chains:
                for w in writers:
                    if w < p_:
                        preds[p_].add(w)
                    elif w > c_:
                        preds[w].add(c_)
        produced = set()
        inputs = []
        for i in range(n):
            inputs.append({x for x in res_r[i] if x not in produced})
            produced |= res_w[i]
        fixed = sorted((t, o) for t, o in self.at.items())

        def fixed_writes(x, after):
            return next((t for t, o in fixed if t >= after and x in resources(o, 'w')), None)

        def forbidden_write(x, t):
            """A fixed op reads x after t, and the value it reads is not a job's (no fixed write of x between)."""
            for tr, o in fixed:
                if tr <= t or x not in resources(o, 'r'):
                    continue
                if o.allow & {ops[0].chain}:
                    return False
                wt = max((tw for tw, ow in fixed if tw < tr and x in resources(ow, 'w')), default=None)
                return wt is None or wt < t
            return False

        def flag_ok(i, t, place):
            # Every register or flag the op reads from an earlier op of the job: no fixed op overwrites it between.
            for x in res_r[i]:
                if str(x).startswith(('mem', 'io:')):
                    continue
                prod = [j for j in preds[i] if x in res_w[j]]
                if not prod and not str(x).startswith('flag'):
                    continue
                tp = max((place[j] for j in prod), default=first - 1)
                if any(tp < tf < t and x in resources(o, 'w') for tf, o in fixed):
                    return False
            return True

        earliest = [first] * n
        for attempt in range(64):
            place = {}
            done_at = {}
            busy = dict(self.busy)
            t = first
            stuck = None
            while t < last and len(place) < n:
                if t in busy or t in self.reserved:
                    t += 1
                    continue
                chosen = None
                for i in range(n):
                    if i in place or earliest[i] > t:
                        continue
                    if any(j not in place or done_at[j] > t for j in preds[i]):
                        continue
                    k = ops[i].clocks
                    if t + k > last or any((u in busy or u in self.reserved or u // 8 != t // 8)
                                           for u in range(t, t + k)):
                        continue
                    bad = False
                    for x in inputs[i]:
                        if x in getattr(ops[i], 'live', ()):
                            continue                # read as it is now: a free-running count
                        tw = fixed_writes(x, first)
                        if tw is not None and tw <= t:
                            bad = True
                    for x in res_w[i]:
                        if not str(x).startswith(('flag', 'mem', 'io:')) and forbidden_write(x, t):
                            bad = True
                        if str(x).startswith('flag') and forbidden_write(x, t):
                            bad = True
                    if bad:
                        continue
                    if not flag_ok(i, t, place):
                        stuck = i
                        continue
                    if chosen is None:
                        chosen = i
                        if k > 1 or not all(u not in busy and u not in self.reserved and u // 8 == t // 8
                                            for u in (t, t + 1)):
                            break
                        continue                    # a single at the start of a free run: is a 2-clock op ready?
                    if k > 1:
                        chosen = i
                        break
                if chosen is None:
                    t += 1
                    continue
                place[chosen] = t
                done_at[chosen] = t + ops[chosen].clocks
                for u in range(t, t + ops[chosen].clocks):
                    busy[u] = t
                t += ops[chosen].clocks
            # A flag consumer blocked by a fixed op: move its producer past that op and try again.
            moved = False
            if stuck is not None and stuck not in place:
                for x in res_r[stuck]:
                    if str(x).startswith(('mem', 'io:')):
                        continue
                    prod = [j for j in preds[stuck] if x in res_w[j] and j in place]
                    for j in prod:
                        tf = min((tf for tf, o in fixed if tf > place[j] and x in resources(o, 'w')), default=None)
                        if tf is not None and earliest[j] <= tf:
                            earliest[j] = tf + 1
                            moved = True
            if not moved:
                break
        for i, tt in place.items():
            self.put(tt, ops[i])
            if why and not ops[i].comment:
                ops[i].comment = why
        return [ops[i] for i in range(n) if i not in place]

    def fill(self):
        for s in range(self.start, self.end):
            if s not in self.busy and s not in self.reserved:
                self.put(s, nop())

    def lines(self):
        res = []
        s = getattr(self, 'emit_from', self.start)
        while s < self.end:
            for lab in self.labels.get(s, []):
                res.append(f'{lab}:')
            ins = self.at.get(s)
            if ins is None:
                raise ValueError(f'{self.name}: slot c{s // 8} s{s % 8} is empty')
            c, k = divmod(s, 8)
            note = f'  {self.notes[c]}' if k == 0 and self.notes.get(c) else ''
            cm = f'; {self.name} c{c} s{k}' + (f' [{ins.comment}]' if ins.comment else '') + note
            if hasattr(ins, 'parts'):
                res.append(f'\t{ins.parts[0].text}\t{cm}')
                res.append(f'\t{ins.parts[1].text}\t; {self.name} c{c} s{k + 1} (skipped: 2 clocks either way)')
            else:
                res.append(f'\t{ins.text}\t{cm}')
            for sub in self.inserts.get(s, []):
                res.extend(sub.lines())
            s += ins.clocks
        res.extend(self.raw_tail)
        return res


class Hazard(Exception):
    pass


def check_chains(seg, state=None):
    """Walk the segment's instructions in order. A job instruction may read a register or flag only if its last
    writer is its own job, or wrote it before the job began; a fixed instruction may read one a job wrote only if it
    allows that job. Returns the state at the segment's end, to carry into a successor (times made negative)."""
    st_ = dict(state or {})       # name -> (chain, time)
    started = dict(st_.pop('__started__', {}))
    last_writer = dict(st_.pop('__lastw__', {}))
    for s in sorted(seg.at):
        ins = seg.at[s]
        t = s - seg.start
        ch = ins.chain
        if ch != 'fix' and ch not in started:
            started[ch] = t
        if getattr(ins, 'after', None):
            for f in (C, Zf, T):
                if ins.fr & f:
                    lw_ = last_writer.get(f)
                    if lw_ is None or ins.after not in lw_.text:
                        raise Hazard(f'{seg.name} c{s // 8} s{s % 8} {ins}: its flag comes from '
                                     f'{lw_.text if lw_ else "before the segment"}, not {ins.after}')
        keys = list(ins.rd) + [f'flag{f}' for f in (C, Zf, T) if ins.fr & f]
        for key in keys:
            w = st_.get(key)
            if w is None:
                continue
            wch, wt = w
            if ch == 'fix':
                if wch != 'fix' and wch not in ins.allow:
                    raise Hazard(f'{seg.name} c{s // 8} s{s % 8} {ins}: reads {key}, last written by job {wch}')
            elif wch != ch and wch not in ins.allow and wt >= started[ch]:
                raise Hazard(f'{seg.name} c{s // 8} s{s % 8} {ins} (job {ch}): reads {key}, written by {wch} '
                             f'after the job began')
        for x in ins.wr:
            st_[x] = (ch, t)
        for f in (C, Zf, N, Vf, S, H, T):
            if ins.fw & f:
                st_[f'flag{f}'] = (ch, t)
                last_writer[f] = ins
    span = seg.end - seg.start
    res = {k: (v[0], v[1] - span) for k, v in st_.items()}
    res['__started__'] = {k: v - span for k, v in started.items()}
    res['__lastw__'] = last_writer
    return res


# ==== The bookkeeping jobs =============================================================================================
def inc_zh():
    return Ins('inc r31', rd=['ZH'], wr=['ZH'], fw=INCF)


def job_bonly(b):
    """A wrong $3B read the 6502 doesn't see (TAIL_S, STROBE_B): the log entry, the sticky bits, and one more count of
    the read's wrong bits in H3B's low 16 bits, a carry out of those queued for a page end. b: the register holding
    the wrong bits."""
    return chain([
        andi('XH', 0x0F), ori('XH', LOG >> 8),             # the ring, $1000-$1FFF: wrapped before each entry
        st('X+', 'PR'), st('X+', 'YR'), st('X+', b), st('X+', 'RR'),
        or_('S3B', b),
        st('Y', b),                                         # the pattern, at the carry queue's tail
        mov('ZL', b), ldi('ZH', H3B >> 8),
        ld('VR', 'Z'), subi('VR', 0xFF), st('Z', 'VR'),     # +1; C clear only if the low byte was $FF
        inc_zh(),
        ld('VR', 'Z'), sbci('VR', 0xFF),                    # the high byte takes the carry; C clear only if it wrapped
        sbci('YL', 0xFF),                                   # the queue's tail moves on only on a wrap
        st('Z', 'VR'),
    ], 'B')


def job_marked(b, kind='p'):
    """A wrong $3C read the 6502 doesn't see, because the wrong page held the right byte (RSIL, XSIL, STROBE_D): a
    log entry marked as not yet counted, and one more pending (GPIOR2, mod 256), for the next pause to count, the
    $3C sticky bits with them. b: the register holding the $3B read's wrong bits.
    kind 'p': the entry's page byte has bit 6 cleared ($80-$BE where a real page is $C0-$FE).
    kind 'r': the entry is (r, Y, b, p), the wrong page first: below $80 (RSIL's page read below $80), then p."""
    if kind == 'r':
        first, last = [st('X+', 'RR')], [st('X+', 'PR')]
    else:
        first, last = [mov('VR', 'PR'), andi('VR', 0xBF), st('X+', 'VR')], [st('X+', 'RR')]
    return chain([
        or_('S3B', b),
        andi('XH', 0x0F), ori('XH', LOG >> 8),
        *first, st('X+', 'YR'), st('X+', b), *last,
        inp('VR', 'GPIOR2'), inc('VR'), out('GPIOR2', 'VR'),
    ], 'M')


def job_visible():
    """A miss the 6502 sees (STROBE_J): the log entry, the sticky bits, and both histograms in full, H3B by
    (b != 0), H3C by (r != p). Reads BB = b + y, YR, PR, RR, VR; leaves BB = A, the 6502's A after eor Ident,x."""
    ops = [
        mov('ZL', 'BB'), sub('ZL', 'YR'),
        mov('BB', 'VR'), eor('BB', 'PR'),
        andi('XH', 0x0F), ori('XH', LOG >> 8),
        st('X+', 'PR'), st('X+', 'YR'), st('X+', 'ZL'), st('X+', 'RR'),
        or_('S3B', 'ZL'),
        ldi('ZH', H3B >> 8), cp('K00', 'ZL'),
    ]
    for k in range(4):
        ops += [ld('VR', 'Z'), adc('VR', 'K00'), st('Z', 'VR')] + ([inc_zh()] if k < 3 else [])
    ops += [mov('VR', 'RR'), eor('VR', 'PR'), or_('S3C', 'VR'), mov('ZL', 'VR'), ldi('ZH', H3C >> 8),
            cp('K00', 'ZL')]
    for k in range(4):
        ops += [ld('VR', 'Z'), adc('VR', 'K00'), st('Z', 'VR')] + ([inc_zh()] if k < 3 else [])
    return chain(ops, 'J')


def job_absorb():
    """One carry from the H3B queue into H3B's high 16 bits, or none if the queue is empty: in the second half of
    every clean Read iteration."""
    return chain([
        inp('ZL', 'GPIOR1'), ldi('VR', 0), mov('ZH', 'YH'),
        pair(cpse('ZL', 'YL'), ldi('VR', 1)),            # VR = 1 if the queue holds a carry
        ld('ZL', 'Z'), ldi('ZH', (H3B >> 8) + 2),        # its pattern; plane 2
        ld('BB', 'Z'), add('BB', 'VR'), st('Z', 'BB'),
        inc_zh(),
        ld('BB', 'Z'), adc('BB', 'K00'), st('Z', 'BB'),
        inp('ZL', 'GPIOR1'), add('ZL', 'VR'), out('GPIOR1', 'ZL'),
    ], 'Q')


def job_pass(inject):
    """Once a pass, at Pass: Y = 0, the minute's countdown (TCNT0:OCR0A) and a request byte, either of which makes a
    status line due at this pass's end (GPIOR0 bit 7)."""
    ops = [
        mov('YR', 'K00'),
        inp('ZL', 'TCNT0'), inp('ZH', 'OCR0A'), sbiw('ZL', 1), out('TCNT0', 'ZL'), out('OCR0A', 'ZH'),
        inp('VR', 'SREG'), bst('VR', 1),                                    # T = Z: the count reached 0
        inp('VR', 'GPIOR0'), bld('VR', F_DUE),
        lds('ZL', 0xC0), andi('ZL', 0x80), or_('VR', 'ZL'),                # UCSR0A RXC0: a byte came in
        out('GPIOR0', 'VR'),
    ]
    return chain(ops, 'P')


# ==== Building blocks ==================================================================================================
def read_cycle(sg, c, lo, hi, note, addr):
    sg.cycle(c, lo, hi, note=note, addr=addr, rw='R', who='RAM')


def mega_read(sg, c, lo, hi, note, addr, guard=None, who='MEGA'):
    """A read the Mega answers as the ROM or the VIA: PORTF already holds the byte; DDRF on at slot 5. guard: drive
    only if that register's bit 7 is set (sbrc at 5, out at 6)."""
    sg.cycle(c, lo, hi, note=note, addr=addr, rw='R', who=who if guard is None else 'GUARD')
    if guard is None:
        sg.put(8 * c + 5, out('DDRF', 'KFF'), 'drive')
    else:
        sg.put(8 * c + 5, pair(sbrc(guard, 7), out('DDRF', 'KFF')), 'drive unless the page is the RAM\'s')


def release(sg, c):
    sg.put(8 * c + 3, out('DDRF', 'K00'), 'release the data port')


def write_cycle(sg, c, lo, hi, note, addr, wreg):
    """A write the Mega makes as the CPU: wreg = BLR - 2 (RWB low) at slot 0, + 1 (PHI2 high) at slot 3; PORTF holds
    the byte; DDRF on at slot 5, released at the next cycle's slot 3."""
    sg.cycle(c, lo, hi, blo=wreg, bhi=wreg, note=note, addr=addr, rw='W', who='MEGA')
    sg.put(8 * c + 3, inc(wreg), 'PHI2 high, RWB low')
    sg.put(8 * c + 5, out('DDRF', 'KFF'), 'drive')


def sample(sg, c, reg):
    sg.put(8 * c + 7, inp(reg, 'PINF'), 'the checked read')


READ_TAIL = [(5, 'K13', 0x0213, '$0213 R RAM: cmp Ident,x ($DD)'),
             (6, 'K14', 0x0214, '$0214 R RAM: $00'),
             (7, 'K15', 0x0215, '$0215 R RAM: $BF'),
             (9, 'K16', 0x0216, '$0216 R RAM: bne Strobe ($D0)'),
             (10, 'K17', 0x0217, '$0217 R RAM: $0A'),
             (11, 'K18', 0x0218, '$0218 R RAM: iny ($C8), or the taken bne\'s dummy read'),
             (12, 'K19', 0x0219, '$0219 R RAM: iny\'s dummy read'),
             (13, 'K19', 0x0219, '$0219 R RAM: bne Read ($D0)'),
             (14, 'K1A', 0x021A, '$021A R RAM: $F6'),
             (15, 'K1B', 0x021B, '$021B R RAM: the taken bne\'s dummy read, or inx ($E8)')]
IDENT = '$BFpp R ROM: Ident,x, the byte p (the Mega)'


def hot_head(sg, prefix, inj=False):
    """Cycles 0-7 of a Read iteration: lda ($3B),y and the first half of cmp. Branches to <prefix>_CROSS when b + y
    crosses a page (cycle 3) and to <prefix>_TAIL when either pointer byte read wrong (cycle 6)."""
    read_cycle(sg, 0, 'KA', 'K02', '$0211 R RAM: lda ($3B),y ($B1)', 0x0211)
    sg.put(3, inc('KA'), 'KA = $12')
    read_cycle(sg, 1, 'KA', 'K02', '$0212 R RAM: $3B', 0x0212)
    read_cycle(sg, 2, 'K3B', 'K00', '$003B R RAM: the pointer\'s low byte, $00 (checked)', 0x003B)
    sample(sg, 2, 'BB')
    read_cycle(sg, 3, 'K3C', 'K00', '$003C R RAM: the page byte p (checked: the read under test)', 0x003C)
    sg.put(27, add('BB', 'YR'), 'BB = b + y; C: a page crossed')
    if not inj:
        sg.put(29, br('brcs', f'{prefix}_CROSS', C, after='add r15'))
    sg.put(30, dec('KA'), 'KA = $11 (a taken brcs skips this: CROSS still needs $12)')
    sample(sg, 3, 'RR')
    if inj:
        sg.put(35, out('PORTF', 'TR'), 'the injected page byte')
        mega_read(sg, 4, 'BB', 'TR', '$xx:yy R ROM: the injected page\'s fill byte', None, guard='TR')
    else:
        sg.put(35, out('PORTF', 'RR'), 'the page byte as read')
        mega_read(sg, 4, 'BB', 'RR', '$rr:yy R ROM: the fill byte of the page read (the RAM drives if it read below '
                  '$80)', None, guard='RR')
    sample(sg, 4, 'VR')
    read_cycle(sg, 5, 'K13', 'K02', READ_TAIL[0][3], 0x0213)
    release(sg, 5)
    if inj:
        sg.put(47, mov('RR', 'TR'), 'the injected byte stands for the read')
    else:
        sg.put(45, cp('RR', 'PR'), 'the page byte right,')
        sg.put(46, cpc('BB', 'YR'), 'and the low byte $00?')
    read_cycle(sg, 6, 'K14', 'K02', READ_TAIL[1][3], 0x0214)
    if inj:
        sg.put(53, rjmp('HOT_TAIL'))
    else:
        sg.put(53, br('brne', f'{prefix}_TAIL', after='cpc r15'))
    read_cycle(sg, 7, 'K15', 'K02', READ_TAIL[2][3], 0x0215)


def stub_cross(B, name):
    """lda ($3B),y crossed a page: in RR at cycle 3, then the dummy read of $0212 and on to CROSS."""
    sg = B.seg(name, 8 * 3 + 7)
    sg.label(name, 8 * 3 + 7)
    sample(sg, 3, 'RR')
    read_cycle(sg, 4, 'KA', 'K02', '$0212 R RAM: the page cross\'s dummy read of the operand', 0x0212)
    sg.put(35, mov('TR', 'RR'), 'TR = the page read + 1')
    sg.put(37, inc('TR'))
    sg.put(38, rjmp('CROSS_5'))
    return sg


def stub_tail(B, name, tailm):
    sg = B.seg(name, 8 * 6 + 7)
    sg.label(name, 8 * 6 + 7)
    sg.put(55, cp('RR', 'PR'), 'the page byte right?')
    read_cycle(sg, 7, 'K15', 'K02', READ_TAIL[2][3], 0x0215)
    sg.put(59, mov('TR', 'BB'))
    sg.put(61, br('brne', tailm, after='cp r20, r19'))
    sg.put(62, rjmp('TAIL_S_8'))
    return sg


def stub_tailm(B, name, tailr):
    """The page byte read wrong, no page crossed. On a page of $80 or more cycle 4 read the ROM, whose fill byte is
    the page read, so cmp always sees the miss (on to TAIL_M). Below $80 the RAM answered cycle 4 and its byte
    decides (the TAIL_R stub)."""
    sg = B.seg(name, 63)
    sg.label(name, 63)
    sg.put(63, bst('RR', 7), 'T: the page read is the ROM\'s')
    mega_read(sg, 8, 'PR', 'KBF', IDENT, None)
    sg.put(67, out('PORTF', 'PR'), 'Ident\'s byte')
    sg.put(70, br('brtc', tailr, T, after='bst r20'))
    read_cycle(sg, 9, 'K16', 'K02', READ_TAIL[3][3], 0x0216)
    release(sg, 9)
    sg.put(77, rjmp('TAIL_M_B'))
    return sg


def stub_tailr(B, name, rsil):
    """The page byte read below $80, so the RAM answered cycle 4: does cmp see that byte?"""
    sg = B.seg(name, 72)
    sg.label(name, 72)
    read_cycle(sg, 9, 'K16', 'K02', READ_TAIL[3][3], 0x0216)
    release(sg, 9)
    sg.put(77, cp('VR', 'PR'), 'does cmp see it?')
    sg.put(78, br('breq', rsil, after='cp r21, r19'))
    read_cycle(sg, 10, 'K17', 'K02', READ_TAIL[4][3], 0x0217)
    sg.put(85, rjmp('TAIL_V'))
    return sg


def head_copy(B, seg, name, upto, body):
    """A copy of seg's head (its slots before `upto`) ending in rjmp to `body`, the label at upto + 2 in seg: so a
    branch from anywhere near can enter seg. seg then emits only from upto + 2."""
    st_ = B.seg(name, seg.start)
    for s_, ins in sorted(seg.at.items()):
        if s_ < upto:
            st_.put(s_, copy.deepcopy(ins))
    st_.notes = dict(seg.notes)
    st_.put(upto, rjmp(body))
    st_.label(name, seg.start)
    st_.fill()
    return st_


def stub_pe(B, name, c):
    """From a Read iteration's last cycle (c, $021B) into the page end: inx's dummy read of $021C."""
    sg = B.seg(name, 8 * c + 7, pool=['TR'])
    sg.label(name, 8 * c + 7)
    read_cycle(sg, c + 1, 0x1C, 'K02', '$021C R RAM: inx\'s dummy read', 0x021C)
    sg.put(8 * (c + 1) + 5, rjmp('PAGEEND_1'))
    sg.resolve_addresses({**CONST})
    sg.fill()
    return sg


def read_tail(sg, first, last, skip_drive_cycle=False):
    for c, lo, a, note in READ_TAIL:
        if first <= c <= last:
            read_cycle(sg, c, lo, 'K02', note, a)


# ==== The replay (normal and inject builds) =============================================================================
class Build:
    def __init__(self, name):
        self.name = name
        self.segs = []
        self.byname = {}

    def seg(self, name, start=0, pool=()):
        s = Seg(name, start, pool)
        self.segs.append(s)
        self.byname[name] = s
        return s


def env():
    return dict(CONST)


def build_replay(B, inject):
    E = env()
    layout = []

    # ---- HOT: a Read iteration with both pointer bytes right ---------------------------------------------------------
    hot = B.seg('HOT')
    hot.label('HOT_TOP', 0)
    hot_head(hot, 'HOT')
    hot.put(61, rjmp('HOT_B'))
    hot.label('HOT_B', 63)
    mega_read(hot, 8, 'PR', 'KBF', IDENT + ' (PORTF holds p since cycle 4)', None)
    read_tail(hot, 9, 15)
    release(hot, 9)
    hot.put(123, inc('YR'), 'iny')
    hot.put(125, br('breq', 'HOT_PE', after='inc r18'))
    hot.put(126, rjmp('HOT_TOP'))
    # The second half (HOT_B on), which every entry runs whole: one carry from the H3B queue, if any.
    rest = hot.schedule(job_absorb(), 63, 123, 'the carry queue')
    if rest:
        raise ValueError(f'HOT: {len(rest)} ops of the absorb left over: {rest}')
    hot.fill()
    check_chains(hot)
    hot.inserts[61] = [stub_cross(B, 'HOT_CROSS'), stub_tail(B, 'HOT_TAIL', 'HOT_TAILM'),
                       stub_tailm(B, 'HOT_TAILM', 'HOT_TAILR'), stub_tailr(B, 'HOT_TAILR', 'HOT_RSIL')]
    for sg in hot.inserts[61]:
        sg.fill()
    layout += [hot, stub_pe(B, 'HOT_PE', 15)]

    # ---- TAIL_S: only the $3B read was wrong, no page crossed; the 6502 sees nothing ---------------------------------
    ts = B.seg('TAIL_S', 64)
    ts.label('TAIL_S_8', 64)
    mega_read(ts, 8, 'PR', 'KBF', IDENT + ' (PORTF holds p since cycle 4)', None)
    read_tail(ts, 9, 15)
    release(ts, 9)
    ts.put(123, inc('YR'), 'iny')
    ts.put(126, rjmp('HEAD_S_TOP'))
    jb = chain([sub('TR', 'YR')], 'B') + job_bonly('TR')
    rest = ts.schedule(jb, 64, 123, 'the $3B miss')
    ts.fill()
    layout.append(ts)

    # ---- HEAD_S: the next iteration's first half, finishing TAIL_S's bookkeeping ------------------------------------
    hs = B.seg('HEAD_S')
    hs.label('HEAD_S_TOP', 0)
    hot_head(hs, 'HEAD_S')
    hs.put(61, rjmp('HOT_B'))
    rest = hs.schedule(rest, 0, 27, 'the $3B miss, continued')
    if rest:
        raise ValueError(f'HEAD_S: {len(rest)} bookkeeping ops left over: {rest}')
    hs.fill()
    hs.inserts[61] = [stub_cross(B, 'HEAD_S_CROSS'), stub_tail(B, 'HEAD_S_TAIL', 'HEAD_S_TAILM'),
                      stub_tailm(B, 'HEAD_S_TAILM', 'HEAD_S_TAILR'), stub_tailr(B, 'HEAD_S_TAILR', 'HEAD_S_RSIL')]
    for sg in hs.inserts[61]:
        sg.fill()
    st_ = check_chains(ts)
    check_chains(hs, st_)
    layout.append(hs)

    # ---- TAIL_M: the page byte read wrong on a page of $80 or more (no page crossed): cmp sees it ----------------
    tm = B.seg('TAIL_M', 79)
    tm.label('TAIL_M_B', 79)
    tm.put(79, mov('VR', 'RR'), 'v: the page\'s fill byte, the page read')
    read_cycle(tm, 10, 'K17', 'K02', READ_TAIL[4][3], 0x0217)
    tm.label('TAIL_V', 87)
    read_cycle(tm, 11, 'K18', 'K02', '$0218 R RAM: the taken bne\'s dummy read', 0x0218)
    tm.put(91, ldi('TR', 0x22), 'Strobe\'s address $22')
    tm.put(94, rjmp('STROBE_J'))
    tm.fill()
    layout.append(tm)

    # RSIL: the page byte read below $80 and the RAM there held p: cmp sees nothing. Entered through its head's copies.
    rs = B.seg('RSIL', 80)
    read_tail(rs, 10, 15)
    rs.reserved |= {85, 86}
    rs.put(123, inc('YR'), 'iny')
    rs.put(125, br('breq', 'RSIL_PE', after='inc r18'))
    rs.put(126, rjmp('HOT_TOP'))
    rest = rs.schedule(chain([sub('TR', 'YR')], 'M') + job_marked('TR', 'r'), 80, 123, 'a miss cmp didn\'t see')
    if rest:
        raise ValueError(f'RSIL: {len(rest)} ops left over: {rest}')
    rs.reserved -= {85, 86}
    rs.fill()
    rs.emit_from = 87
    rs.label('RSIL_B', 87)
    check_chains(rs)
    layout += [rs, stub_pe(B, 'RSIL_PE', 15)]
    for prefix in ('HOT', 'HEAD_S'):
        B.byname[prefix].inserts[61].append(head_copy(B, rs, f'{prefix}_RSIL', 85, 'RSIL_B'))

    # ---- CROSS: b + y crossed a page; the read of page (r + 1) comes a cycle later ------------------------------------
    cx = B.seg('CROSS', 40)
    cx.label('CROSS_5', 40)
    cx.put(43, out('PORTF', 'TR'), 'the page after the one read')
    mega_read(cx, 5, 'BB', 'TR', '$(r+1):(b+y) R ROM: the next page\'s fill byte (the RAM if below $80)', None,
              guard='TR')
    sample(cx, 5, 'VR')
    read_cycle(cx, 6, 'K13', 'K02', READ_TAIL[0][3], 0x0213)
    release(cx, 6)
    cx.put(53, pair(sbrc('TR', 7), mov('VR', 'TR')), 'v')
    cx.put(55, cp('VR', 'PR'), 'does cmp see it?')
    read_cycle(cx, 7, 'K14', 'K02', READ_TAIL[1][3], 0x0214)
    cx.put(61, br('breq', 'XSIL', after='cp r21, r19'))
    cx.put(62, dec('KA'), 'KA = $11')
    read_cycle(cx, 8, 'K15', 'K02', READ_TAIL[2][3], 0x0215)
    cx.put(67, out('PORTF', 'PR'), 'Ident\'s byte')
    mega_read(cx, 9, 'PR', 'KBF', IDENT, None)
    read_cycle(cx, 10, 'K16', 'K02', READ_TAIL[3][3], 0x0216)
    release(cx, 10)
    read_cycle(cx, 11, 'K17', 'K02', READ_TAIL[4][3], 0x0217)
    read_cycle(cx, 12, 'K18', 'K02', '$0218 R RAM: the taken bne\'s dummy read', 0x0218)
    cx.put(99, ldi('TR', 0x22), 'Strobe\'s address $22')
    cx.put(102, rjmp('STROBE_J'))
    cx.fill()
    layout.append(cx)

    xs = B.seg('XSIL', 63)
    xs.label('XSIL', 63)
    xs.put(63, dec('KA'), 'KA = $11')
    read_cycle(xs, 8, 'K15', 'K02', READ_TAIL[2][3], 0x0215)
    xs.put(67, out('PORTF', 'PR'), 'Ident\'s byte')
    mega_read(xs, 9, 'PR', 'KBF', IDENT, None)
    read_cycle(xs, 10, 'K16', 'K02', READ_TAIL[3][3], 0x0216)
    release(xs, 10)
    read_cycle(xs, 11, 'K17', 'K02', READ_TAIL[4][3], 0x0217)
    for c, lo, a_, note in READ_TAIL[5:]:
        read_cycle(xs, c + 1, lo, 'K02', note, a_)
    xs.put(131, inc('YR'), 'iny')
    xs.put(133, br('breq', 'XSIL_PE', after='inc r18'))
    xs.put(134, rjmp('HOT_TOP'))
    rest = xs.schedule(chain([mov('TR', 'BB'), sub('TR', 'YR')], 'M') + job_marked('TR'), 63, 131,
                       'a miss cmp didn\'t see')
    if rest:
        raise ValueError(f'XSIL: {len(rest)} ops left over')
    xs.fill()
    check_chains(xs)
    layout += [xs, stub_pe(B, 'XSIL_PE', 16)]

    # ---- PAGEEND: inx, cpx #$FF, bne Page; then Page (stx $3C, ldy #0) or the pass end ------------------------------
    pe = B.seg('PAGEEND', 8 * 16 + 7, pool=['K1B'])
    pe.label('PAGEEND_1', 8 * 16 + 7)
    read_cycle(pe, 17, 'TR', 'K02', '$021C R RAM: cpx #$FF ($E0)', 0x021C)
    pe.put(8 * 17 + 3, inc('PR'), 'inx')
    read_cycle(pe, 18, 0x1D, 'K02', '$021D R RAM: $FF', 0x021D)
    read_cycle(pe, 19, 0x1E, 'K02', '$021E R RAM: bne Page ($D0)', 0x021E)
    read_cycle(pe, 20, 0x1F, 'K02', '$021F R RAM: $ED', 0x021F)
    pe.put(8 * 20 + 7, cpi('PR', 0xFF), 'cpx #$FF')
    read_cycle(pe, 21, 0x20, 'K02', '$0220 R RAM: the taken bne\'s dummy read, or bra Pass ($80)', 0x0220)
    pe.put(8 * 21 + 5, br('breq', 'PASSEND', after='cpi r19, 0xFF'))
    read_cycle(pe, 22, 0x0D, 'K02', '$020D R RAM: stx $3C ($86)', 0x020D)
    read_cycle(pe, 23, 0x0E, 'K02', '$020E R RAM: $3C', 0x020E)
    pe.put(8 * 23 + 3, mov('RR', 'BLR'), 'RWB low for the write')
    pe.put(8 * 23 + 5, sub('RR', 'K02'))
    pe.put(8 * 23 + 7, out('PORTF', 'PR'), 'the page to write')
    write_cycle(pe, 24, 'K3C', 'K00', '$003C W: stx $3C, the new page (the Mega, as the CPU)', 0x003C, 'RR')
    read_cycle(pe, 25, 0x0F, 'K02', '$020F R RAM: ldy #0 ($A0)', 0x020F)
    release(pe, 25)
    read_cycle(pe, 26, 0x10, 'K02', '$0210 R RAM: $00', 0x0210)
    if inject:
        # Entering page $D7: the countdown (OCR0B) ticks, and at 0 this page's first read is injected and the count
        # goes back to 80. ZL ends $50 on an injection, else 0; the branch at cycle 25 then takes cycle 26's copy.
        pe.put(8 * 24 + 7, cpi('ZL', 0), 'inject?')
        pe.at[8 * 24 + 7].allow = {'I'}
        pe.put(8 * 25 + 5, ldi('K1B', 0x10), 'address $10')
        pe.put(8 * 25 + 6, br('brne', 'PE_INJ', after='cpi r30, 0x00'))
    pe.put(8 * 26 + 6, rjmp('HOT_TOP'))
    pe.put(8 * 26 + 3, ldi('K1B', 0x1B), 'K1B back to $1B for the Read loop')
    pe.resolve_addresses(E | {'TR': 0x1C})
    if inject:
        jinj = chain([
            mov('TR', 'PR'), subi('TR', INJ_PAGE), cpi('TR', 1),              # C: the new page is $D7
            inp('ZH', 'OCR0B'), sbc('ZH', 'K00'),                             # the count ticks only then
            cpi('ZH', 1), sbc('ZL', 'ZL'), andi('ZL', INJ_EVERY),             # ZL = $50: it reached 0, inject
            add('ZH', 'ZL'), out('OCR0B', 'ZH'),                              # and back to 80
        ], 'I')
        rest = pe.schedule(jinj, 8 * 17 + 4, 8 * 24 + 7, 'inject: the countdown')
        if rest:
            raise ValueError(f'PAGEEND: {len(rest)} ops of the injection countdown left over: {rest}')
    pe.fill()
    check_chains(pe)
    layout.append(pe)
    if inject:
        pi = B.seg('PE_INJ', 8 * 26)
        pi.label('PE_INJ', 8 * 26)
        read_cycle(pi, 26, 'K1B', 'K02', '$0210 R RAM: $00 (then the injected read)', 0x0210)
        pi.put(8 * 26 + 3, ldi('K1B', 0x1B), 'K1B back to $1B for the Read loop')
        pi.put(8 * 26 + 6, rjmp('HOT_INJ'))
        pi.fill()
        layout.append(pi)

    # PASSEND: bra Pass; then a status line if one is due, before Pass's first cycle goes on.
    ps = B.seg('PASSEND', 8 * 21 + 7, pool=['TR', 'K1B'])
    ps.label('PASSEND', 8 * 21 + 7)
    read_cycle(ps, 22, 0x21, 'K02', '$0221 R RAM: $DE', 0x0221)
    read_cycle(ps, 23, 0x22, 'K02', '$0222 R RAM: the taken bra\'s dummy read', 0x0222)
    ps.resolve_addresses(E)
    ps.put(8 * 23 + 5, sbis('GPIOR0', F_DUE), 'a status line due?')
    ps.end = 8 * 23 + 6
    ps.fill()
    ps.raw_tail = [
        f'\trjmp PASS_TOP\t; PASSEND c23 s6 [no line: on to Pass] (skipped when one is due: sbis takes 2 clocks)',
        f'\tnop\t; PASSEND c23 s7 [a line is due]',
        f'PAUSE_P1:',
        f'\tout {ioa("PORTB")}, {rn("BLR")}\t; PASS c0 s0 [PHI2 falls; the pause begins]  $0200 R RAM: ldx #$C0',
        f'\tjmp PAUSE\t; [the pause: untimed]',
    ]
    layout.append(ps)

    # ---- PASS: ldx #$C0, stx $3C, ldy #0, then the reference read lda ($3B),y, cmp, bra Strobe ------------------------
    pa = B.seg('PASS', 0, pool=['TR', 'K1B'])
    pa.label('PASS_TOP', 0)
    pa.label('PASS_S1', 1)
    read_cycle(pa, 0, 'K00', 'K02', '$0200 R RAM: ldx #$C0 ($A2) (a status line\'s pause, if due, is here)', 0x0200)
    read_cycle(pa, 1, 0x01, 'K02', '$0201 R RAM: $C0', 0x0201)
    pa.put(8 * 1 + 3, ldi('PR', 0xC0), 'ldx #$C0')
    pa.put(8 * 0 + 3, subi('BLR', 0x80), 'the LED: toggled once a pass')
    pa.put(8 * 0 + 5, subi('BHR', 0x80))
    read_cycle(pa, 2, 'K02', 'K02', '$0202 R RAM: stx $3C ($86)', 0x0202)
    read_cycle(pa, 3, 0x03, 'K02', '$0203 R RAM: $3C', 0x0203)
    pa.put(8 * 3 + 3, mov('RR', 'BLR'), 'RWB low for the write')
    pa.put(8 * 3 + 5, sub('RR', 'K02'))
    pa.put(8 * 3 + 7, out('PORTF', 'PR'), 'the page to write')
    write_cycle(pa, 4, 'K3C', 'K00', '$003C W: stx $3C, $C0 (the Mega, as the CPU)', 0x003C, 'RR')
    read_cycle(pa, 5, 0x04, 'K02', '$0204 R RAM: ldy #0 ($A0)', 0x0204)
    release(pa, 5)
    read_cycle(pa, 6, 0x05, 'K02', '$0205 R RAM: $00', 0x0205)
    read_cycle(pa, 7, 0x06, 'K02', '$0206 R RAM: lda ($3B),y ($B1): the reference read', 0x0206)
    read_cycle(pa, 8, 0x07, 'K02', '$0207 R RAM: $3B', 0x0207)
    read_cycle(pa, 9, 'K3B', 'K00', '$003B R RAM: the pointer\'s low byte, $00 (checked)', 0x003B)
    sample(pa, 9, 'BB')
    read_cycle(pa, 10, 'K3C', 'K00', '$003C R RAM: the page byte, $C0 (checked)', 0x003C)
    sample(pa, 10, 'RR')
    pa.put(8 * 11 + 3, out('PORTF', 'RR'), 'the page byte as read')
    mega_read(pa, 11, 'BB', 'RR', '$rr:bb R ROM: the fill byte of the page read (Y is 0)', None, guard='RR')
    sample(pa, 11, 'VR')
    read_cycle(pa, 12, 0x08, 'K02', '$0208 R RAM: cmp Ident,x ($DD)', 0x0208)
    release(pa, 12)
    pa.put(8 * 12 + 5, pair(sbrc('RR', 7), mov('VR', 'RR')), 'v')
    pa.put(8 * 12 + 7, out('PORTF', 'PR'), 'Ident\'s byte')
    read_cycle(pa, 13, 0x09, 'K02', '$0209 R RAM: $00', 0x0209)
    pa.put(8 * 13 + 3, cp('RR', 'PR'), 'both pointer bytes right?')
    pa.put(8 * 13 + 5, cpc('BB', 'K00'))
    read_cycle(pa, 14, 0x0A, 'K02', '$020A R RAM: $BF', 0x020A)
    pa.put(8 * 14 + 5, br('brne', 'REF_EV', after='cpc r15, r0'))
    pa.put(8 * 13 + 7, ldi('ZH', 0x0C), 'address $0C, for REF_VIS')

    def ref_rest(sg, first, target, lo16=0x0B, lo17=0x0C):
        if first <= 15:
            mega_read(sg, 15, 'PR', 'KBF', IDENT, None)
        if first <= 16:
            read_cycle(sg, 16, lo16, 'K02', '$020B R RAM: bra Strobe ($80)', 0x020B)
            release(sg, 16)
        read_cycle(sg, 17, lo17, 'K02', '$020C R RAM: $15', 0x020C)
        read_cycle(sg, 18, 0x0D, 'K02', '$020D R RAM: bra\'s dummy read', 0x020D)
        sg.put(8 * 18 + 3, ldi('TR', 0x22), 'Strobe\'s address $22')
        sg.put(8 * 18 + 6, rjmp(target))

    ref_rest(pa, 15, 'STROBE_C')
    pa.resolve_addresses(E)
    rest = pa.schedule(job_pass(inject), 0, 8 * 13 + 7, 'once a pass')
    if rest:
        raise ValueError(f'PASS: {len(rest)} ops left over: {rest}')
    pa.fill()
    check_chains(pa)
    layout.append(pa)

    # REF_EV: a pointer byte read wrong in the reference read. Only the $3B read: STROBE_D (the 6502 sees nothing).
    re_ = B.seg('REF_EV', 8 * 14 + 7, pool=['K1B'])
    re_.label('REF_EV', 8 * 14 + 7)
    re_.put(8 * 14 + 7, cp('RR', 'PR'), 'the page byte wrong?')
    mega_read(re_, 15, 'PR', 'KBF', IDENT, None)
    re_.put(8 * 15 + 3, ldi('K1B', 0x0B), 'address $0B, for this cycle 16 and REF_M\'s')
    re_.put(8 * 15 + 6, br('brne', 'REF_M', after='cp r20, r19'))
    re_.put(8 * 15 + 7, mov('K15', 'BB'), 'b, for the $3B miss (Y is 0)')
    ref_rest(re_, 16, 'STROBE_D', lo16='K1B')
    re_.resolve_addresses(E)
    re_.fill()
    layout.append(re_)
    # REF_M: the page byte read wrong: STROBE_J if cmp sees it (REF_VIS), STROBE_D if the wrong page (below $80, the
    # RAM's) held $C0 there. cpse skips the jump to REF_VIS when the byte is right: two clocks either way.
    rm = B.seg('REF_M', 8 * 16, pool=['K1B'])
    rm.label('REF_M', 8 * 16)
    read_cycle(rm, 16, 'K1B', 'K02', '$020B R RAM: bra Strobe ($80)', 0x020B)
    release(rm, 16)
    rm.put(8 * 16 + 5, cpse('VR', 'PR'), 'does cmp see it? (equal: skip the jump to REF_VIS)')
    rm.end = 8 * 16 + 6
    rm.resolve_addresses(E | {'K1B': 0x0B})
    rm.fill()
    rm.raw_tail = ['\trjmp REF_VIS\t; REF_M c16 s6 [cmp sees it: on to STROBE_J] (skipped when the byte was right)']
    layout.append(rm)
    rd = B.seg('REF_D', 8 * 16 + 7, pool=['K1B'])
    rd.label('REF_D', 8 * 16 + 7)
    rd.put(8 * 17 + 3, mov('K15', 'BB'), 'b')
    ref_rest(rd, 17, 'STROBE_D')
    rd.resolve_addresses(E)
    rd.fill()
    layout.append(rd)
    rv = B.seg('REF_VIS', 8 * 17, pool=['K1B'])
    rv.label('REF_VIS', 8 * 17)
    ref_rest(rv, 17, 'STROBE_J', lo17='ZH')
    rv.resolve_addresses(E)
    rv.fill()
    layout.append(rv)

    # ---- STROBE: stz VIA_ORA (PA0 falls), eor Ident,x, bne Miss ---------------------------------------------------
    def strobe(name, job=None, why=''):
        sg = B.seg(name, 0, pool=['TR', 'K1B'])
        sg.label(name, 0)
        read_cycle(sg, 0, 'TR', 'K02', '$0222 R RAM: stz $9401 ($9C): Strobe', 0x0222)
        read_cycle(sg, 1, 0x23, 'K02', '$0223 R RAM: $01', 0x0223)
        read_cycle(sg, 2, 0x24, 'K02', '$0224 R RAM: $94', 0x0224)
        sg.put(8 * 1 + 3, mov('K17', 'BLR'), 'RWB low for the write')
        sg.put(8 * 1 + 5, sub('K17', 'K02'))
        sg.put(8 * 2 + 3, out('PORTF', 'K00'), 'stz\'s $00')
        sg.put(8 * 2 + 5, mov('K16', 'BHR'), 'PHI2 high, PA0 still high')
        sg.put(8 * 2 + 6, subi('BHR', PB_PA0), 'then PA0 low')
        write_cycle(sg, 3, 0x01, 0x94, '$9401 W: stz VIA_ORA, $00 (the Mega, as the CPU)', 0x9401, 'K17')
        sg.cycle(4, 0x25, 'K02', bhi='K16', note='$0225 R RAM: eor Ident,x ($5D); PA0 falls at slot 5',
                 addr=0x0225)
        release(sg, 4)
        sg.put(8 * 4 + 5, out('PORTB', 'BHR'), 'PA0 falls: the VIA\'s write took effect')
        sg.put(8 * 4 + 6, subi('BLR', PB_PA0))
        read_cycle(sg, 5, 0x26, 'K02', '$0226 R RAM: $00', 0x0226)
        read_cycle(sg, 6, 0x27, 'K02', '$0227 R RAM: $BF', 0x0227)
        sg.put(8 * 6 + 3, out('PORTF', 'PR'), 'Ident\'s byte')
        mega_read(sg, 7, 'PR', 'KBF', IDENT, None)
        read_cycle(sg, 8, 0x28, 'K02', '$0228 R RAM: bne Miss ($D0)', 0x0228)
        release(sg, 8)
        read_cycle(sg, 9, 0x29, 'K02', '$0229 R RAM: $02', 0x0229)
        return sg

    def refrise(sg):
        read_cycle(sg, 10, 0x2A, 'K02', '$022A R RAM: bra Rise ($80): A is 0', 0x022A)
        read_cycle(sg, 11, 0x2B, 'K02', '$022B R RAM: $1D', 0x022B)
        read_cycle(sg, 12, 0x2C, 'K02', '$022C R RAM: bra\'s dummy read', 0x022C)
        sg.put(8 * 12 + 6, rjmp('RISE_R1'))

    def finish_ref(sg, job, why):
        refrise(sg)
        sg.put(8 * 11 + 3, clr('K14'), 'MissWait\'s count: 1, no wait')
        sg.put(8 * 11 + 5, inc('K14'))
        sg.resolve_addresses(E | {'TR': 0x22})
        sg.put(8 * 12 + 3, ldi('K1B', 0x49), 'RISE_R1\'s address $49')
        if job:
            rest = sg.schedule(job, 0, 8 * 12 + 6, why)
            if rest:
                raise ValueError(f'{sg.name}: {len(rest)} ops left over: {rest}')
        sg.fill()
        check_chains(sg)
        layout.append(sg)

    finish_ref(strobe('STROBE_C'), None, '')
    finish_ref(strobe('STROBE_D'), job_marked('K15'), 'a reference read\'s miss cmp didn\'t see')

    # STROBE_J: a miss the 6502 sees: bne Miss taken, bit #$20, bne ProbeMiss.
    sj = strobe('STROBE_J')
    read_cycle(sj, 10, 0x2A, 'K02', '$022A R RAM: the taken bne\'s dummy read', 0x022A)
    read_cycle(sj, 11, 0x2C, 'K02', '$022C R RAM: bit #$20 ($89): Miss', 0x022C)
    read_cycle(sj, 12, 0x2D, 'K02', '$022D R RAM: $20', 0x022D)
    read_cycle(sj, 13, 0x2E, 'K02', '$022E R RAM: bne ProbeMiss ($D0)', 0x022E)
    read_cycle(sj, 14, 0x2F, 'K02', '$022F R RAM: $0C', 0x022F)
    read_cycle(sj, 15, 0x30, 'K02', '$0230 R RAM: eor #$FF ($49), or the taken bne\'s dummy read', 0x0230)
    b_ = sj.put(8 * 15 + 3, bst('BB', 5), 'T: the probed bit, D5, read wrong')
    b_.allow = {'J'}
    sj.put(8 * 15 + 5, br('brtc', 'J_OTHER', T, after='bst r15, 5'))
    sj.put(8 * 15 + 6, rjmp('PROBE_16'))
    sj.resolve_addresses(E | {'TR': 0x22})
    jv = job_visible()
    rest = sj.schedule(jv, 0, 8 * 15 + 3, 'the miss')
    sj.fill()
    stj = check_chains(sj)
    jo = B.seg('J_OTHER', 8 * 15 + 7, pool=['TR', 'K1B'])
    jo.label('J_OTHER', 8 * 15 + 7)
    read_cycle(jo, 16, 0x31, 'K02', '$0231 R RAM: $FF', 0x0231)
    jo.put(8 * 16 + 5, rjmp('OTHER_16'))
    jo.resolve_addresses(E)
    jo.fill()
    sj.inserts[8 * 15 + 6] = [jo]

    def miss_tail(sg, c, a, wait, other):
        """From and $9400 (cycle c, address a) through sta $9400 and lda #wait [bra MissWait] and MissWait's first
        pass, unrolled, to the jump into its loop with the remaining count."""
        read_cycle(sg, c, a & 0xFF, 'K02', f'${a:04X} R RAM: and $9400 ($2D)', a)
        sg.put(8 * c + 5, lds('K13', V['ORB']), 'the record, as the VIA holds it')
        read_cycle(sg, c + 1, (a + 1) & 0xFF, 'K02', f'${a + 1:04X} R RAM: $00', a + 1)
        sg.put(8 * (c + 1) + 3, out('PORTF', 'K13'), 'ORB, for the VIA\'s read')
        read_cycle(sg, c + 2, (a + 2) & 0xFF, 'K02', f'${a + 2:04X} R RAM: $94', a + 2)
        mega_read(sg, c + 3, 'K00', 0x94, '$9400 R VIA: ORB, the record (the Mega, as the VIA)', 0x9400, who='VIA')
        read_cycle(sg, c + 4, (a + 3) & 0xFF, 'K02', f'${a + 3:04X} R RAM: sta $9400 ($8D)', a + 3)
        release(sg, c + 4)
        for k, (ins, why) in enumerate([(com('BB'), 'A = ~(the bits that read wrong)'), (and_('BB', 'K13'),
                                        'and the record'), (out('PORTF', 'BB'), 'the new record, for sta')]):
            ins.allow = {'J'}
            sg.put(8 * (c + 4) + 5 + k, ins, why)
        read_cycle(sg, c + 5, (a + 4) & 0xFF, 'K02', f'${a + 4:04X} R RAM: $00', a + 4)
        x = sg.put(8 * (c + 5) + 5, sts(V['ORB'], 'BB'), 'the VIA keeps it')
        x.allow = {'J'}
        read_cycle(sg, c + 6, (a + 5) & 0xFF, 'K02', f'${a + 5:04X} R RAM: $94', a + 5)
        sg.put(8 * (c + 6) + 3, mov('K17', 'BLR'), 'RWB low for the write')
        sg.put(8 * (c + 6) + 5, sub('K17', 'K02'))
        write_cycle(sg, c + 7, 'K00', 0x94, '$9400 W: sta VIA_ORB, the new record (the Mega, as the CPU)', 0x9400,
                    'K17')
        read_cycle(sg, c + 8, (a + 6) & 0xFF, 'K02', f'${a + 6:04X} R RAM: lda #{wait} ($A9)', a + 6)
        release(sg, c + 8)
        read_cycle(sg, c + 9, (a + 7) & 0xFF, 'K02', f'${a + 7:04X} R RAM: #{wait}', a + 7)
        k = c + 9
        if other:
            for d, note in ((8, 'bra MissWait ($80)'), (9, '$0A'), (10, 'bra\'s dummy read')):
                k += 1
                read_cycle(sg, k, (a + d) & 0xFF, 'K02', f'${a + d:04X} R RAM: {note}', a + d)
        for n in range(UNROLL):
            for ad, note in ((0x0246, f'dec a ($3A): MissWait, pass {n + 1}'), (0x0247, 'dec a\'s dummy read'),
                             (0x0247, 'bne MissWait ($D0)'), (0x0248, '$FD'),
                             (0x0249, 'the taken bne\'s dummy read')):
                k += 1
                read_cycle(sg, k, ad & 0xFF, 'K02', f'${ad:04X} R RAM: {note}', ad)
        sg.put(8 * (k - 1) + 5, ldi('ZL', wait - UNROLL), 'MissWait\'s remaining passes')
        sg.put(8 * (k - 1) + 6, mov('K14', 'ZL'))
        sg.put(8 * k + 3, ldi('TR', 0x46), 'MW_TOP\'s address')
        sg.put(8 * k + 6, rjmp('MW_TOP'))
        return k

    po = B.seg('OTHER', 8 * 16 + 7, pool=['TR', 'K1B'])
    po.label('OTHER_16', 8 * 16 + 7)
    end = miss_tail(po, 17, 0x0232, 4, True)
    po.resolve_addresses(E | {'TR': 0x31})
    pp = B.seg('PROBE', 8 * 16, pool=['TR', 'K1B'])
    pp.label('PROBE_16', 8 * 16)
    read_cycle(pp, 16, 'K3C', 'K02', '$023C R RAM: eor #$FF ($49): ProbeMiss', 0x023C)
    read_cycle(pp, 17, 0x3D, 'K02', '$023D R RAM: $FF', 0x023D)
    endp = miss_tail(pp, 18, 0x023E, 14, False)
    pp.resolve_addresses(E)
    return layout, (sj, po, pp, rest, stj, endp, end)


def finish_miss_paths(B, layout, pieces):
    sj, po, pp, rest, stj, endp, end = pieces
    # The rest of the miss's bookkeeping, in both continuations; MissWait's count goes in last.
    for sg, last in ((po, end), (pp, endp)):
        ops = copy.deepcopy(rest)
        left = sg.schedule(ops, sg.start, 8 * (last - 1) + 5, 'the miss, continued')
        if left:
            raise ValueError(f'{sg.name}: {len(left)} ops of the miss\'s bookkeeping left over: {left}')
        sg.fill()
        check_chains(sg, stj)
    layout += [sj, po, pp]


def build_tail(B, layout):
    """MW_TOP: MissWait's loop (dec a, bne), whose last cycle is Rise's first; then Rise, bra Next, and Next: iny,
    bne Read. The reference paths enter at RISE_R1 with the count at 1."""
    E = env()
    mw = B.seg('MW', 0, pool=['TR', 'K1B'])
    mw.label('MW_TOP', 0)
    read_cycle(mw, 0, 'TR', 'K02', '$0246 R RAM: dec a ($3A): MissWait', 0x0246)
    mw.put(3, inc('TR'))
    read_cycle(mw, 1, 'TR', 'K02', '$0247 R RAM: dec a\'s dummy read', 0x0247)
    read_cycle(mw, 2, 'TR', 'K02', '$0247 R RAM: bne MissWait ($D0)', 0x0247)
    mw.put(8 * 2 + 3, inc('TR'))
    read_cycle(mw, 3, 'TR', 'K02', '$0248 R RAM: $FD', 0x0248)
    mw.put(8 * 3 + 3, ldi('K1B', 0x49), 'RISE_R1\'s address')
    mw.label('RISE_R1', 32)
    read_cycle(mw, 4, 'K1B', 'K02', '$0249 R RAM: the taken bne\'s dummy read, or lda #$FF ($A9): Rise', 0x0249)
    mw.put(8 * 4 + 3, dec('K14'), 'MissWait\'s count')
    mw.put(8 * 4 + 5, ldi('TR', 0x46))
    mw.put(8 * 4 + 6, br('brne', 'MW_TOP', after='dec r8'))
    read_cycle(mw, 5, 0x4A, 'K02', '$024A R RAM: $FF', 0x024A)
    read_cycle(mw, 6, 0x4B, 'K02', '$024B R RAM: sta $9401 ($8D)', 0x024B)
    read_cycle(mw, 7, 0x4C, 'K02', '$024C R RAM: $01', 0x024C)
    read_cycle(mw, 8, 0x4D, 'K02', '$024D R RAM: $94', 0x024D)
    mw.put(8 * 7 + 3, mov('K17', 'BLR'), 'RWB low for the write')
    mw.put(8 * 7 + 5, sub('K17', 'K02'))
    mw.put(8 * 8 + 3, out('PORTF', 'KFF'), 'sta\'s $FF')
    mw.put(8 * 8 + 5, mov('K16', 'BHR'), 'PHI2 high, PA0 still low')
    mw.put(8 * 8 + 6, subi('BHR', 0x100 - PB_PA0), 'then PA0 high')
    write_cycle(mw, 9, 0x01, 0x94, '$9401 W: sta VIA_ORA, $FF (the Mega, as the CPU)', 0x9401, 'K17')
    mw.cycle(10, 0x4E, 'K02', bhi='K16', note='$024E R RAM: bra Next ($80); PA0 rises at slot 5', addr=0x024E)
    release(mw, 10)
    mw.put(8 * 10 + 5, out('PORTB', 'BHR'), 'PA0 rises: the VIA\'s write took effect')
    mw.put(8 * 10 + 6, subi('BLR', 0x100 - PB_PA0))
    read_cycle(mw, 11, 0x4F, 'K02', '$024F R RAM: $C8', 0x024F)
    read_cycle(mw, 12, 0x50, 'K02', '$0250 R RAM: bra\'s dummy read', 0x0250)
    for c, lo, a, note in READ_TAIL[5:]:
        read_cycle(mw, c + 2, lo, 'K02', note.replace('the taken bne\'s dummy read', 'bne\'s dummy read'), a)
    mw.put(8 * 17 + 3, inc('YR'), 'iny')
    mw.put(8 * 17 + 5, br('breq', 'MW_PE', after='inc r18'))
    mw.put(8 * 17 + 6, rjmp('HOT_TOP'))
    mw.resolve_addresses(E | {'TR': 0x46})
    # Put back the constants the miss paths borrowed: K13-K17 and K1B.
    restore = []
    for k in ('K13', 'K14', 'K15', 'K16', 'K17'):
        restore += [ldi('TR', CONST[k]), mov(k, 'TR')]
    restore += [ldi('K1B', 0x1B)]
    mw.at[8 * 17 + 1].allow = {'R'}                     # $021B: K1B, put back by the restores
    rest = mw.schedule(chain(restore, 'R'), 8 * 4 + 7, 8 * 17 + 1, 'the constants back')
    if rest:
        raise ValueError(f'MW: {len(rest)} restores left over')
    mw.fill()
    check_chains(mw)
    layout += [mw, stub_pe(B, 'MW_PE', 17)]


def build_inject_head(B, layout):
    """HOT_INJ: page $D7's first read, on an injection pass: the page byte stands as p with one bit flipped (D5 and
    D0 by turns) whatever the RAM returned, so the miss path replays as for a real miss."""
    hi = B.seg('HOT_INJ')
    hi.label('HOT_INJ', 0)
    hot_head(hi, 'HOT_INJ', inj=True)
    hi.put(5, lds('TR', V['INJBIT']), 'the bit to flip')
    hi.put(13, eor('TR', 'PR'), 'TR = p ^ bit')
    ops = chain([lds('ZL', V['INJBIT']), ldi('ZH', 0x21), eor('ZL', 'ZH'), sts(V['INJBIT'], 'ZL')], 'I')
    rest = hi.schedule(ops, 14, 53, 'the next injection')
    if rest:
        raise ValueError('HOT_INJ: left over')
    hi.fill()
    check_chains(hi)
    layout.append(hi)


# ==== The untimed code: reset, the RAM's contents, the pause and its status line ======================================
def untimed(build, loop_bytes):
    L = []
    a = L.append
    a('; ==== Reset ==========================================================================================')
    a('reset:')
    a('\tcli')
    a('\tclr r0')
    a('\tout _SFR_IO_ADDR(SREG), r0')
    a('\tin r16, _SFR_IO_ADDR(MCUSR)\t; the watchdog off: WDRF clear, then WDCE|WDE and 0 within 4 cycles')
    a('\tandi r16, ~(1<<WDRF)')
    a('\tout _SFR_IO_ADDR(MCUSR), r16')
    a('\tldi r16, (1<<WDCE)|(1<<WDE)')
    a('\tsts WDTCSR, r16')
    a('\tsts WDTCSR, r0')
    a(f'\tldi r16, lo8({RAMEND})')
    a('\tout _SFR_IO_ADDR(SPL), r16')
    a(f'\tldi r16, hi8({RAMEND})')
    a('\tout _SFR_IO_ADDR(SPH), r16')
    a('\tout _SFR_IO_ADDR(EIND), r0')
    a('\tout _SFR_IO_ADDR(RAMPZ), r0')
    a('\tldi r16, (1<<JTD)|(1<<PUD)\t; JTAG off (written twice within four cycles), and every pull-up off')
    a('\tout _SFR_IO_ADDR(MCUCR), r16')
    a('\tout _SFR_IO_ADDR(MCUCR), r16')
    a(f'\tldi r16, 0x{PB_RWB | PB_PA0:02X}\t; PORTB: PHI2 low, RWB high, PA0 high, the LED off; the value, then the direction')
    a('\tout _SFR_IO_ADDR(PORTB), r16')
    a(f'\tldi r16, 0x{DDRB_OUT:02X}')
    a('\tout _SFR_IO_ADDR(DDRB), r16')
    a('\tout _SFR_IO_ADDR(PORTA), r0')
    a('\tldi r16, 0x80\t; A15 high: the RAM deselected until the first write')
    a('\tout _SFR_IO_ADDR(PORTC), r16')
    a('\tldi r16, 0xFF')
    a('\tout _SFR_IO_ADDR(DDRA), r16')
    a('\tout _SFR_IO_ADDR(DDRC), r16')
    a('\tout _SFR_IO_ADDR(PORTF), r0\t; the data port an input, floating (PUD)')
    a('\tout _SFR_IO_ADDR(DDRF), r0')
    a('\tout _SFR_IO_ADDR(TCCR0A), r0\t; Timer0 stopped: TCNT0, OCR0A and OCR0B hold the countdown')
    a('\tout _SFR_IO_ADDR(TCCR0B), r0')
    a('\tsts TCCR1A, r0\t; Timer1 free-running at clk/8, for the pause\'s length')
    a('\tldi r16, 2')
    a('\tsts TCCR1B, r16')
    a('\tldi r16, (1<<U2X0)|(1<<TXC0)\t; USART0: 1,000,000 baud (U2X, UBRR 1), 8N1')
    a('\tsts UCSR0A, r16')
    a('\tsts UBRR0H, r0')
    a('\tldi r16, 1')
    a('\tsts UBRR0L, r16')
    a('\tldi r16, (1<<UCSZ01)|(1<<UCSZ00)')
    a('\tsts UCSR0C, r16')
    a('\tldi r16, (1<<RXEN0)|(1<<TXEN0)')
    a('\tsts UCSR0B, r16')
    a('\tldi r26, 0x00\t; SRAM $0200-$1FFF cleared: the variables, histograms, queue and log')
    a('\tldi r27, 0x02')
    a('1:\tst X+, r0')
    a('\tcpi r27, 0x20')
    a('\tbrne 1b')
    a('\tldi r16, 0xFF')
    a(f'\tsts 0x{V["ORB"]:04X}, r16\t; the VIA\'s ORB: all high')
    a('\tldi r16, 0x20')
    a(f'\tsts 0x{V["INJBIT"]:04X}, r16\t; inject: D5 first')
    a(f'\tldi r16, 0x{LOG & 0xFF:02X}')
    a(f'\tsts 0x{V["LASTX"]:04X}, r16')
    a(f'\tldi r16, 0x{LOG >> 8:02X}')
    a(f'\tsts 0x{V["LASTX"] + 1:04X}, r16')
    a('\tout _SFR_IO_ADDR(GPIOR0), r0\t; no line due, no injection yet')
    a('\tout _SFR_IO_ADDR(GPIOR1), r0\t; the carry queue\'s head')
    a('\tout _SFR_IO_ADDR(GPIOR2), r0\t; marked entries pending')
    a('\tldi r16, 1')
    a('\tout _SFR_IO_ADDR(OCR0B), r16\t; inject: passes to the next injection (the first pass injects)')
    a(f'\tldi r16, lo8({PASSES_PER_LINE})')
    a('\tout _SFR_IO_ADDR(TCNT0), r16\t; passes until the next line, lo')
    a(f'\tldi r16, hi8({PASSES_PER_LINE})')
    a('\tout _SFR_IO_ADDR(OCR0A), r16\t; and hi')
    a('\trcall banner')
    a('\trcall raminit')
    if build in P2_CYCLES:
        a('\trcall setregs2')
        a('\tjmp L2_C1')
        a('')
        L += setregs2(build)
    else:
        a('\trcall setregs')
        a('\tjmp PASS_TOP')
    a('')
    a('setregs:\t; the replay\'s registers')
    for k, v in CONST.items():
        rr = REG[k]
        if k in UPPER:
            a(f'\tldi {rr}, 0x{v:02X}')
        else:
            a(f'\tldi r16, 0x{v:02X}')
            a(f'\tmov {rr}, r16')
    a(f'\tldi {REG["BLR"]}, 0x{PB_RWB | PB_PA0:02X}')
    a(f'\tldi {REG["BHR"]}, 0x{PB_RWB | PB_PA0 | PB_PHI2:02X}')
    a(f'\tclr {REG["YR"]}')
    a(f'\tldi {REG["PR"]}, 0xC0')
    a(f'\tclr {REG["S3B"]}')
    a(f'\tclr {REG["S3C"]}')
    a(f'\tldi r26, 0x{LOG & 0xFF:02X}')
    a(f'\tldi r27, 0x{LOG >> 8:02X}')
    a('\tclr r28')
    a(f'\tldi r29, 0x{QPAGE:02X}')
    a('\tret')
    a('')
    a('; The RAM\'s contents, set once as the reset code leaves them: $3B = $00, $3C = $C0, and the 80 loop bytes at')
    a('; $0200. Plain write cycles, RWB low throughout, so RB stays high while the Mega drives.')
    a('raminit:')
    a('\tldi r22, 0x3B')
    a('\tldi r23, 0x00')
    a('\tldi r24, 0x00')
    a('\trcall ramwrite')
    a('\tldi r22, 0x3C')
    a('\tldi r24, 0xC0')
    a('\trcall ramwrite')
    a('\tldi r30, lo8(loopbytes)')
    a('\tldi r31, hi8(loopbytes)')
    a('\tldi r22, 0x00')
    a('\tldi r23, 0x02')
    a('1:\tlpm r24, Z+')
    a('\trcall ramwrite')
    a('\tinc r22')
    a(f'\tcpi r22, {len(loop_bytes)}')
    a('\tbrne 1b')
    a('\tret')
    a('ramwrite:\t; r23:r22 the address (below $8000), r24 the byte')
    a('\tout _SFR_IO_ADDR(PORTA), r22')
    a('\tout _SFR_IO_ADDR(PORTC), r23')
    a('\tout _SFR_IO_ADDR(PORTF), r24')
    a(f'\tldi r16, 0x{PB_PA0:02X}\t; RWB low, PHI2 low: WB and RB high')
    a('\tout _SFR_IO_ADDR(PORTB), r16')
    a('\tldi r16, 0xFF')
    a('\tout _SFR_IO_ADDR(DDRF), r16\t; drive')
    a(f'\tldi r16, 0x{PB_PA0 | PB_PHI2:02X}\t; PHI2 high: WB low, the write')
    a('\tout _SFR_IO_ADDR(PORTB), r16')
    a('\tnop')
    a('\tnop')
    a('\tnop')
    a(f'\tldi r16, 0x{PB_PA0:02X}\t; PHI2 low: WB rises, the RAM latches')
    a('\tout _SFR_IO_ADDR(PORTB), r16')
    a('\tout _SFR_IO_ADDR(DDRF), r0\t; release')
    a(f'\tldi r16, 0x{PB_PA0 | PB_RWB:02X}\t; RWB high')
    a('\tout _SFR_IO_ADDR(PORTB), r16')
    a('\tret')
    a('')
    L += pause2_code(build) if build in P2_CYCLES else pause_code(build)
    L += [
        '; ==== Data in flash ==================================================================================',
        '\t.balign 2',
        'loopbytes:\t; scoperom.bin\'s loop, $A03B-$A08A, as copied to $0200',
    ]
    for i in range(0, len(loop_bytes), 16):
        L.append('\t.byte ' + ', '.join(f'0x{x:02X}' for x in loop_bytes[i:i + 16]))
    L += ['\t.balign 2', 'pow10:\t; 10^14 .. 10^0, 6 bytes each, little-endian']
    for e in range(14, -1, -1):
        v = 10 ** e
        L.append('\t.byte ' + ', '.join(f'0x{(v >> (8 * k)) & 0xFF:02X}' for k in range(6)))
    return L


def pause_code(build):
    """The pause: entered at Pass's first cycle with PHI2 low (RB and WB high) and the data port released. Nothing
    here touches PORTA, PORTB, PORTC, PORTF or DDRF. It ends by jumping to Pass's slot 1, so the replay goes on where
    it stopped."""
    s = []
    a = s.append
    a('; ==== The pause: the status line ====================================================================')
    a('PAUSE:')
    a('\tpush r16')
    a('\tpush r17')
    a('\tlds r16, TCNT1L\t; Timer1 at the pause\'s start')
    a('\tlds r17, TCNT1H')
    a(f'\tsts 0x{V["T1"]:04X}, r16')
    a(f'\tsts 0x{V["T1"] + 1:04X}, r17')
    for k in range(2, 30):
        if k not in (16, 17, 23, 24):       # S3B and S3C: the pause adds to them, and they stay
            a(f'\tpush r{k}')
    a('\tandi r27, 0x0F\t; the log pointer (each entry wraps it first, so it may rest at $2000)')
    a(f'\tori r27, 0x{LOG >> 8:02X}')
    a(f'\tsts 0x{V["SAVEX"]:04X}, r26\t; saved before the helpers use X')
    a(f'\tsts 0x{V["SAVEX"] + 1:04X}, r27')
    a("\tldi r16, 'T'\t; the reason: the minute, unless a byte came in")
    a('\tin r17, _SFR_IO_ADDR(TCNT0)')
    a('\tin r18, _SFR_IO_ADDR(OCR0A)')
    a('\tor r17, r18')
    a('\tbreq 1f')
    a("\tldi r16, 'Q'")
    a('1:\tlds r17, UCSR0A')
    a('\tsbrs r17, RXC0')
    a('\trjmp 2f')
    a('\tlds r17, UDR0')
    a("\tcpi r17, 'D'")
    a('\tbrne 2f')
    a("\tldi r16, 'D'")
    a(f'2:\tsts 0x{V["REASON"]:04X}, r16')
    # 1. The H3B carry queue, all of it.
    a('; 1. every queued carry into H3B\'s high 16 bits')
    a('\tin r30, _SFR_IO_ADDR(GPIOR1)')
    a('3:\tcp r30, r28')
    a('\tbreq 4f')
    a('\tmov r20, r30')
    a(f'\tldi r31, 0x{QPAGE:02X}')
    a('\tld r30, Z\t; the pattern')
    a(f'\tldi r31, 0x{(H3B >> 8) + 2:02X}')
    a('\tld r21, Z')
    a('\tsubi r21, 0xFF')
    a('\tst Z, r21')
    a('\tinc r31')
    a('\tld r21, Z')
    a('\tsbci r21, 0xFF')
    a('\tst Z, r21')
    a('\tmov r30, r20')
    a('\tinc r30')
    a('\trjmp 3b')
    a('4:\tout _SFR_IO_ADDR(GPIOR1), r30')
    # 2. Marked entries.
    a('; 2. the marked log entries: misses cmp didn\'t see, counted here')
    a('\tclr r16')
    a(f'\tsts 0x{V["FOUND"]:04X}, r16')
    a(f'\tsts 0x{V["FOUND"] + 1:04X}, r16')
    a('\tin r16, _SFR_IO_ADDR(GPIOR2)\t; marked entries pending (mod 256)')
    a('\ttst r16')
    a('\tbrne 4f')
    a('\trjmp 7f')
    a('4:')
    a(f'\tldi r30, 0x{LOG & 0xFF:02X}')
    a(f'\tldi r31, 0x{LOG >> 8:02X}')
    a('5:\tld r16, Z\t; byte 0')
    a('\tldd r19, Z+3\t; byte 3')
    a('\tsbrc r16, 7')
    a('\trjmp 51f')
    a('\tsbrs r19, 7\t; byte 0 below $80, byte 3 a page: (r, Y, b, p), RSIL\'s kind')
    a('\trjmp 6f')
    a('\tmov r18, r16\t; r')
    a('\tmov r16, r19\t; p')
    a('\trjmp 52f')
    a('51:\tsbrc r16, 6\t; byte 0 $80-$BF: the page with bit 6 cleared')
    a('\trjmp 6f')
    a('\tori r16, 0x40\t; p')
    a('\tmov r18, r19\t; r')
    a('52:\tst Z, r16\t; the entry, rewritten unmarked: (p, Y, b, r)')
    a('\tstd Z+3, r18')
    a('\tldd r17, Z+2\t; b')
    a('\teor r18, r16\t; r ^ p')
    a(f'\tor {REG["S3B"]}, r17\t; the sticky bits')
    a(f'\tor {REG["S3C"]}, r18')
    a('\tpush r30')
    a('\tpush r31')
    a(f'\tldi r31, 0x{H3B >> 8:02X}')
    a('\tmov r30, r17')
    a('\tcp r0, r17\t; C = (b != 0)')
    a('\trcall bump4')
    a(f'\tldi r31, 0x{H3C >> 8:02X}')
    a('\tmov r30, r18')
    a('\tcp r0, r18\t; C = (r != p)')
    a('\trcall bump4')
    a('\tpop r31')
    a('\tpop r30')
    a(f'\tlds r16, 0x{V["FOUND"]:04X}')
    a(f'\tlds r17, 0x{V["FOUND"] + 1:04X}')
    a('\tsubi r16, 0xFF')
    a('\tsbci r17, 0xFF')
    a(f'\tsts 0x{V["FOUND"]:04X}, r16')
    a(f'\tsts 0x{V["FOUND"] + 1:04X}, r17')
    a('6:\tadiw r30, 4')
    a(f'\tcpi r31, 0x{LOGEND >> 8:02X}')
    a('\tbreq 7f')
    a('\trjmp 5b')
    a('\tin r16, _SFR_IO_ADDR(GPIOR2)\t; lost = (pending - found) mod 256: overwritten before this pause')
    a(f'\tlds r18, 0x{V["FOUND"]:04X}')
    a('\tsub r16, r18')
    a(f'\tlds r18, 0x{V["LOST"]:04X}')
    a('\tadd r18, r16')
    a(f'\tsts 0x{V["LOST"]:04X}, r18')
    for k in range(1, 4):
        a(f'\tlds r18, 0x{V["LOST"] + k:04X}')
        a('\tadc r18, r0')
        a(f'\tsts 0x{V["LOST"] + k:04X}, r18')
    a('\tout _SFR_IO_ADDR(GPIOR2), r0')
    a('7:')
    # 3. Passes.
    a('; 3. the passes since the last line, and the countdown back to 464')
    a(f'\tldi r16, lo8({PASSES_PER_LINE})')
    a(f'\tldi r17, hi8({PASSES_PER_LINE})')
    a('\tin r18, _SFR_IO_ADDR(TCNT0)')
    a('\tin r19, _SFR_IO_ADDR(OCR0A)')
    a('\tsub r16, r18')
    a('\tsbc r17, r19')
    a(f'\tlds r18, 0x{V["PASSES"]:04X}')
    a('\tadd r18, r16')
    a(f'\tsts 0x{V["PASSES"]:04X}, r18')
    for k in range(1, 4):
        a(f'\tlds r18, 0x{V["PASSES"] + k:04X}')
        a('\tadc r18, r17' if k == 1 else '\tadc r18, r0')
        a(f'\tsts 0x{V["PASSES"] + k:04X}, r18')
    a(f'\tldi r16, lo8({PASSES_PER_LINE})')
    a('\tout _SFR_IO_ADDR(TCNT0), r16')
    a(f'\tldi r16, hi8({PASSES_PER_LINE})')
    a('\tout _SFR_IO_ADDR(OCR0A), r16')
    # 5. Reads checked = passes x 32256 = (passes << 15) - (passes << 9).
    a('; 4. reads checked: two a lda ($3B),y, 16,128 of those a pass: passes x 32,256')
    a(f'\tlds r2, 0x{V["PASSES"]:04X}')
    a(f'\tlds r3, 0x{V["PASSES"] + 1:04X}')
    a(f'\tlds r4, 0x{V["PASSES"] + 2:04X}')
    a(f'\tlds r5, 0x{V["PASSES"] + 3:04X}')
    a('\tclr r6')
    a('\tclr r7')
    a('\tldi r16, 9')
    a('1:\tlsl r2')
    a('\trol r3')
    a('\trol r4')
    a('\trol r5')
    a('\trol r6')
    a('\trol r7')
    a('\tdec r16')
    a('\tbrne 1b\t; r7..r2 = passes << 9')
    a('\tmovw r8, r2')
    a('\tmovw r10, r4')
    a('\tmovw r12, r6')
    a('\tldi r16, 6')
    a('1:\tlsl r8')
    a('\trol r9')
    a('\trol r10')
    a('\trol r11')
    a('\trol r12')
    a('\trol r13')
    a('\tdec r16')
    a('\tbrne 1b\t; r13..r8 = passes << 15')
    a('\tsub r8, r2')
    a('\tsbc r9, r3')
    a('\tsbc r10, r4')
    a('\tsbc r11, r5')
    a('\tsbc r12, r6')
    a('\tsbc r13, r7')
    for k in range(6):
        a(f'\tsts 0x{V["CHK"] + k:04X}, r{8 + k}')
    # 5. The line's first half: what needs no scan.
    a('; 5. the line\'s first half, into the transmit buffer')
    a('\tlds r16, UCSR0A')
    a('\tori r16, (1<<TXC0)\t; clear TXC0, so it marks this line\'s last bit')
    a('\tsts UCSR0A, r16')
    a('\tldi r30, lo8(s_rr)')
    a('\tldi r31, hi8(s_rr)')
    a('\trcall puts')
    a(f'\tldi r26, 0x{V["PASSES"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["PASSES"] >> 8:02X}')
    a('\trcall putu32')
    a('\tldi r30, lo8(s_r)')
    a('\tldi r31, hi8(s_r)')
    a('\trcall puts')
    a(f'\tldi r26, 0x{V["CHK"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["CHK"] >> 8:02X}')
    a('\trcall putu48')
    a('\tldi r30, lo8(s_sb)')
    a('\tldi r31, hi8(s_sb)')
    a('\trcall puts')
    a(f'\tmov r20, {REG["S3B"]}')
    a('\trcall puthex')
    a('\tldi r30, lo8(s_sc)')
    a('\tldi r31, hi8(s_sc)')
    a('\trcall puts')
    a(f'\tmov r20, {REG["S3C"]}')
    a('\trcall puthex')
    a('\tldi r30, lo8(s_j9)')
    a('\tldi r31, hi8(s_j9)')
    a('\trcall puts')
    a(f'\tlds r20, 0x{V["ORB"]:04X}')
    a('\trcall puthex')
    a('\tldi r30, lo8(s_l)')
    a('\tldi r31, hi8(s_l)')
    a('\trcall puts')
    a(f'\tldi r26, 0x{V["LOST"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["LOST"] >> 8:02X}')
    a('\trcall putu32')
    a('\tldi r30, lo8(s_t)')
    a('\tldi r31, hi8(s_t)')
    a('\trcall puts')
    a(f'\tlds r16, 0x{V["PAUSEUS"]:04X}')
    a(f'\tlds r17, 0x{V["PAUSEUS"] + 1:04X}')
    a(f'\tsts 0x{V["NUM"]:04X}, r16')
    a(f'\tsts 0x{V["NUM"] + 1:04X}, r17')
    a(f'\tsts 0x{V["NUM"] + 2:04X}, r0')
    a(f'\tsts 0x{V["NUM"] + 3:04X}, r0')
    a(f'\tldi r26, 0x{V["NUM"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["NUM"] >> 8:02X}')
    a('\trcall putu32')
    a('\tldi r30, lo8(s_q)')
    a('\tldi r31, hi8(s_q)')
    a('\trcall puts')
    a(f'\tlds r20, 0x{V["REASON"]:04X}')
    a('\trcall putc')
    # 6. Totals and per-bit sums.
    a('; 6. the totals and the per-bit counts, from the histograms (the line\'s first half going out)')
    a(f'\tldi r30, 0x{V["TOT3B"] & 0xFF:02X}')
    a(f'\tldi r31, 0x{V["TOT3B"] >> 8:02X}')
    a('1:\tst Z+, r0')
    a(f'\tcpi r30, 0x{(V["SUMS"] + 64) & 0xFF:02X}')
    a('\tbrne 1b')
    for kind, base, tot, sums, sreg in (('3B', H3B, V['TOT3B'], V['SUMS'], REG['S3B']),
                                        ('3C', H3C, V['TOT3C'], V['SUMS'] + 32, REG['S3C'])):
        # Only a pattern inside the sticky bits can have a count: its submasks, from the sticky bits down.
        a(f'\tmov r20, {sreg}\t; the patterns of $3{kind[1]}: the submasks of the sticky bits')
        a('\ttst r20')
        a(f'\tbreq sumdone{kind}')
        a(f'sum{kind}:\tmov r30, r20')
        a(f'\tldi r31, 0x{base >> 8:02X}')
        a('\tld r2, Z')
        a('\tinc r31')
        a('\tld r3, Z')
        a('\tinc r31')
        a('\tld r4, Z')
        a('\tinc r31')
        a('\tld r5, Z')
        a('\tmov r16, r2')
        a('\tor r16, r3')
        a('\tor r16, r4')
        a('\tor r16, r5')
        a(f'\tbreq sumnext{kind}')
        a(f'\tldi r30, 0x{tot & 0xFF:02X}')
        a(f'\tldi r31, 0x{tot >> 8:02X}')
        a('\trcall add4')
        a(f'\tldi r30, 0x{sums & 0xFF:02X}')
        a(f'\tldi r31, 0x{sums >> 8:02X}')
        a('\tmov r21, r20')
        a(f'sumbit{kind}:\tsbrc r21, 0')
        a('\trcall add4')
        a('\tadiw r30, 4')
        a('\tlsr r21')
        a(f'\tbrne sumbit{kind}')
        a(f'sumnext{kind}:\trcall pump\t; the line\'s first half goes out meanwhile')
        a('\tmov r16, r20')
        a('\tdec r16')
        a(f'\tand r16, {sreg}')
        a('\tmov r20, r16')
        a(f'\tbrne sum{kind}')
        a(f'sumdone{kind}:')
    # 7. New wrong reads.
    a('; 7. wrong reads since the last line')
    a('\tclr r16')
    a('\tclr r17')
    for k in range(4):
        a(f'\tlds r{2 + k}, 0x{V["TOT3B"] + k:04X}')
    for k in range(4):
        a(f'\tlds r16, 0x{V["TOT3C"] + k:04X}')
        a(f'\t{"add" if k == 0 else "adc"} r{2 + k}, r16')
    for k in range(4):
        a(f'\tlds r16, 0x{V["LAST3B"] + k:04X}')
        a(f'\t{"sub" if k == 0 else "sbc"} r{2 + k}, r16')
    for k in range(4):
        a(f'\tlds r16, 0x{V["LAST3C"] + k:04X}')
        a(f'\t{"sub" if k == 0 else "sbc"} r{2 + k}, r16')
    for k in range(4):
        a(f'\tsts 0x{V["NEW"] + k:04X}, r{2 + k}')
    # 8. The line's second half.
    a('; 8. the line\'s second half')
    for key, fld in (('TOT3B', 's_b'), ('TOT3C', 's_c')):
        a(f'\tldi r30, lo8({fld})')
        a(f'\tldi r31, hi8({fld})')
        a('\trcall puts')
        a(f'\tldi r26, 0x{V[key] & 0xFF:02X}')
        a(f'\tldi r27, 0x{V[key] >> 8:02X}')
        a('\trcall putu32')
    for base, fld in ((V['SUMS'], 's_B'), (V['SUMS'] + 32, 's_C')):
        a(f'\tldi r30, lo8({fld})')
        a(f'\tldi r31, hi8({fld})')
        a('\trcall puts')
        a(f'\tldi r26, 0x{base & 0xFF:02X}')
        a(f'\tldi r27, 0x{base >> 8:02X}')
        a('\tclr r16\t; all eight zero: just "0"')
        a('\tldi r19, 32')
        a('1:\tld r17, X+')
        a('\tor r16, r17')
        a('\tdec r19')
        a('\tbrne 1b')
        a('\tsbiw r26, 32')
        a('\ttst r16')
        a('\tbrne 1f')
        a("\tldi r20, '0'")
        a('\trcall putc')
        a('\trjmp 3f')
        a('1:\tldi r19, 8')
        a('2:\trcall putu32')
        a('\tadiw r26, 4')
        a('\tdec r19')
        a('\tbreq 3f')
        a("\tldi r20, ','")
        a('\trcall putc')
        a('\trjmp 2b')
        a('3:')
    a('\tldi r30, lo8(s_d)')
    a('\tldi r31, hi8(s_d)')
    a('\trcall puts')
    a(f'\tldi r26, 0x{V["NEW"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["NEW"] >> 8:02X}')
    a('\trcall putu32')
    a('\tldi r30, lo8(s_f)')
    a('\tldi r31, hi8(s_f)')
    a('\trcall puts')
    # The first miss since the last line: the log entry at the last line's pointer, if fewer than 1,024 since.
    for k in range(4):
        a(f'\tlds r{2 + k}, 0x{V["NEW"] + k:04X}')
    a('\tmov r16, r2')
    a('\tor r16, r3')
    a('\tor r16, r4')
    a('\tor r16, r5')
    a('\tbrne 1f')
    a("\tldi r20, '-'")
    a('\trcall putc')
    a('\trjmp 3f')
    a('1:\tldi r16, 0x04\t; 1,024 or more since: the entry may be overwritten')
    a('\tcp r3, r16')
    a('\tcpc r4, r0')
    a('\tcpc r5, r0')
    a('\tbrlo 2f')
    a("\tldi r20, '?'")
    a('\trcall putc')
    a('\trjmp 3f')
    a(f'2:\tlds r26, 0x{V["LASTX"]:04X}')
    a(f'\tlds r27, 0x{V["LASTX"] + 1:04X}')
    a('\trcall putentry')
    a('3:\tldi r20, 13')
    a('\trcall putc')
    a("\tldi r20, 10")
    a('\trcall putc')
    # 9. Remember this line.
    a('; 9. this line\'s totals and log pointer, for the next')
    for k in range(4):
        a(f'\tlds r16, 0x{V["TOT3B"] + k:04X}')
        a(f'\tsts 0x{V["LAST3B"] + k:04X}, r16')
        a(f'\tlds r16, 0x{V["TOT3C"] + k:04X}')
        a(f'\tsts 0x{V["LAST3C"] + k:04X}, r16')
    a(f'\tlds r26, 0x{V["SAVEX"]:04X}\t; the log pointer now')
    a(f'\tlds r27, 0x{V["SAVEX"] + 1:04X}')
    a(f'\tsts 0x{V["LASTX"]:04X}, r26')
    a(f'\tsts 0x{V["LASTX"] + 1:04X}, r27')
    a(f'\tlds r16, 0x{V["LINES"]:04X}')
    a('\tsubi r16, 0xFF')
    a(f'\tsts 0x{V["LINES"]:04X}, r16')
    for k in range(1, 4):
        a(f'\tlds r16, 0x{V["LINES"] + k:04X}')
        a('\tsbci r16, 0xFF')
        a(f'\tsts 0x{V["LINES"] + k:04X}, r16')
    # 10. A dump on request.
    a(f'\tlds r16, 0x{V["REASON"]:04X}')
    a("\tcpi r16, 'D'")
    a('\tbrne 5f')
    a('; 10. the log, oldest first, on request')
    a(f'\tlds r26, 0x{V["SAVEX"]:04X}')
    a(f'\tlds r27, 0x{V["SAVEX"] + 1:04X}')
    a('\tldi r19, 0\t; 1,024 entries: 4 x 256')
    a('\tldi r18, 4')
    a('1:\tld r16, X')
    a('\ttst r16')
    a('\tbreq 2f')
    a('\tldi r30, lo8(s_log)')
    a('\tldi r31, hi8(s_log)')
    a('\trcall puts')
    a('\tpush r18')
    a('\tpush r19')
    a('\tpush r26')
    a('\tpush r27')
    a('\trcall putentry')
    a('\tpop r27')
    a('\tpop r26')
    a('\tpop r19')
    a('\tpop r18')
    a("\tldi r20, 13")
    a('\trcall putc')
    a("\tldi r20, 10")
    a('\trcall putc')
    a('\trcall flush\t; the line out of the ring, then a gap: the dump\'s pace (DUMP_GAP_LOOPS)')
    a(f'\tldi r30, lo8({DUMP_GAP_LOOPS})')
    a(f'\tldi r31, hi8({DUMP_GAP_LOOPS})')
    a('3:\tsbiw r30, 1')
    a('\tbrne 3b')
    a('2:\tadiw r26, 4')
    a(f'\tandi r27, 0x0F')
    a(f'\tori r27, 0x{LOG >> 8:02X}')
    a('\tdec r19')
    a('\tbrne 1b')
    a('\tdec r18')
    a('\tbrne 1b')
    a('\tldi r30, lo8(s_end)')
    a('\tldi r31, hi8(s_end)')
    a('\trcall puts')
    a('5:')
    # 11. Wait for the last bit to go, clear the flag, time the pause.
    a('; 11. the buffer out, the last bit gone (TXC0), the flag cleared, the pause timed')
    a('\trcall flush')
    a('1:\tlds r16, UCSR0A')
    a('\tsbrs r16, TXC0')
    a('\trjmp 1b')
    a('\tin r16, _SFR_IO_ADDR(GPIOR0)')
    a(f'\tandi r16, 0x{0xFF ^ (1 << F_DUE):02X}')
    a('\tout _SFR_IO_ADDR(GPIOR0), r16')
    for k in range(29, 1, -1):
        if k not in (16, 17, 23, 24):
            a(f'\tpop r{k}')
    a('\tlds r16, TCNT1L\t; Timer1 at the pause\'s end: its length, in half microseconds')
    a('\tlds r17, TCNT1H')
    a(f'\tlds r0, 0x{V["T1"]:04X}')
    a('\tsub r16, r0')
    a(f'\tlds r0, 0x{V["T1"] + 1:04X}')
    a('\tsbc r17, r0')
    a('\tclr r0')
    a('\tlsr r17')
    a('\tror r16')
    a(f'\tsts 0x{V["PAUSEUS"]:04X}, r16')
    a(f'\tsts 0x{V["PAUSEUS"] + 1:04X}, r17')
    a('\tpop r17')
    a('\tpop r16')
    a(f'\tldi {REG["K1B"]}, 0x1B')
    a('\tjmp PASS_S1')
    a('')
    s += helpers(build)
    return s


def helpers(build):
    """The pause's routines: the counters' arithmetic, the buffered USART output, the number printers, the strings."""
    s = []
    a = s.append
    a('bump4:\t; the 32-bit count at Z (planes a page apart) += C')
    for k in range(4):
        a('\tld r16, Z')
        a('\tadc r16, r0')
        a('\tst Z, r16')
        if k < 3:
            a('\tinc r31')
    a('\tret')
    a('add4:\t; the 32-bit value at Z += r5:r4:r3:r2')
    a('\tld r16, Z')
    a('\tadd r16, r2')
    a('\tst Z, r16')
    for k in range(1, 4):
        a(f'\tldd r16, Z+{k}')
        a(f'\tadc r16, r{2 + k}')
        a(f'\tstd Z+{k}, r16')
    a('\tret')
    a(f'putc:\t; r20 into the transmit ring ($0{TXPAGE:X}00), waiting only while it is full')
    a('\tpush r16')
    a('\tpush r17')
    a('\tpush r30')
    a('\tpush r31')
    a(f'1:\tlds r16, 0x{V["TXW"]:04X}')
    a('\tinc r16')
    a(f'\tlds r17, 0x{V["TXR"]:04X}')
    a('\tcp r16, r17')
    a('\tbrne 2f')
    a('\trcall pump')
    a('\trjmp 1b')
    a('2:\tdec r16')
    a('\tmov r30, r16')
    a(f'\tldi r31, 0x{TXPAGE:02X}')
    a('\tst Z, r20')
    a('\tinc r16')
    a(f'\tsts 0x{V["TXW"]:04X}, r16')
    a('\tpop r31')
    a('\tpop r30')
    a('\tpop r17')
    a('\tpop r16')
    a('pump:\t; one byte from the ring to UDR0, if the USART can take one')
    a('\tpush r16')
    a('\tpush r17')
    a('\tpush r30')
    a('\tpush r31')
    a(f'\tlds r16, 0x{V["TXR"]:04X}')
    a(f'\tlds r17, 0x{V["TXW"]:04X}')
    a('\tcp r16, r17')
    a('\tbreq 1f')
    a('\tlds r17, UCSR0A')
    a('\tsbrs r17, UDRE0')
    a('\trjmp 1f')
    a('\tmov r30, r16')
    a(f'\tldi r31, 0x{TXPAGE:02X}')
    a('\tld r17, Z')
    a('\tsts UDR0, r17')
    a('\tinc r16')
    a(f'\tsts 0x{V["TXR"]:04X}, r16')
    a('1:\tpop r31')
    a('\tpop r30')
    a('\tpop r17')
    a('\tpop r16')
    a('\tret')
    a('flush:\t; the ring, all of it')
    a('1:\trcall pump')
    a(f'\tlds r16, 0x{V["TXR"]:04X}')
    a(f'\tlds r17, 0x{V["TXW"]:04X}')
    a('\tcp r16, r17')
    a('\tbrne 1b')
    a('\tret')
    a('puts:\t; the string at Z in flash')
    a('\tlpm r20, Z+')
    a('\ttst r20')
    a('\tbreq 1f')
    a('\trcall putc')
    a('\trjmp puts')
    a('1:\tret')
    a('puthex:\t; r20 as two hex digits')
    a('\tpush r20')
    a('\tswap r20')
    a('\trcall 1f')
    a('\tpop r20')
    a('1:\tandi r20, 0x0F')
    a('\tcpi r20, 10')
    a('\tbrlo 2f')
    a("\tsubi r20, -('A' - '0' - 10)")
    a("2:\tsubi r20, -'0'")
    a('\trjmp putc')
    a('putentry:\t; the log entry at X: page, Y, $3B read, $3C read, in hex')
    a('\tld r20, X+')
    a('\trcall puthex')
    a("\tldi r20, ','")
    a('\trcall putc')
    a('\tld r20, X+')
    a('\trcall puthex')
    a("\tldi r20, ','")
    a('\trcall putc')
    a('\tld r20, X+')
    a('\trcall puthex')
    a("\tldi r20, ','")
    a('\trcall putc')
    a('\tld r20, X+')
    a('\trjmp puthex')
    a('putu32:\t; the 32-bit value at X, in decimal')
    a('\tld r2, X')
    a('\tadiw r26, 1')
    a('\tld r3, X')
    a('\tadiw r26, 1')
    a('\tld r4, X')
    a('\tadiw r26, 1')
    a('\tld r5, X')
    a('\tsbiw r26, 3')
    a('\tclr r6')
    a('\tclr r7')
    a('\tldi r21, 10\t; 32 bits: 10^9 down')
    a('\tldi r30, lo8(pow10 + 30)')
    a('\tldi r31, hi8(pow10 + 30)')
    a('\trjmp putdec')
    a('putu48:\t; the 48-bit value at X, in decimal')
    a('\tld r2, X+')
    a('\tld r3, X+')
    a('\tld r4, X+')
    a('\tld r5, X+')
    a('\tld r6, X+')
    a('\tld r7, X')
    a('\tsbiw r26, 5')
    a('\tldi r21, 15\t; 48 bits: 10^14 down')
    a('\tldi r30, lo8(pow10)')
    a('\tldi r31, hi8(pow10)')
    a('putdec:\t; r7..r2, by subtracting each power of ten from Z (r21 of them)')
    a('\tmov r16, r2')
    a('\tor r16, r3')
    a('\tor r16, r4')
    a('\tor r16, r5')
    a('\tor r16, r6')
    a('\tor r16, r7')
    a('\tbrne 1f')
    a("\tldi r20, '0'")
    a('\trjmp putc')
    a('1:\tclr r15\t; a digit printed yet?')
    a('6:\tlpm r8, Z+')
    a('\tlpm r9, Z+')
    a('\tlpm r10, Z+')
    a('\tlpm r11, Z+')
    a('\tlpm r12, Z+')
    a('\tlpm r13, Z+')
    a("\tldi r25, '0'")
    a('2:\tcp r2, r8')
    a('\tcpc r3, r9')
    a('\tcpc r4, r10')
    a('\tcpc r5, r11')
    a('\tcpc r6, r12')
    a('\tcpc r7, r13')
    a('\tbrlo 3f')
    a('\tsub r2, r8')
    a('\tsbc r3, r9')
    a('\tsbc r4, r10')
    a('\tsbc r5, r11')
    a('\tsbc r6, r12')
    a('\tsbc r7, r13')
    a('\tinc r25')
    a('\trjmp 2b')
    a("3:\tcpi r25, '0'")
    a('\tbrne 4f')
    a('\ttst r15')
    a('\tbrne 4f')
    a('\tcpi r21, 1')
    a('\tbrne 5f')
    a('4:\tmov r20, r25')
    a('\tpush r30')
    a('\tpush r31')
    a('\trcall putc')
    a('\tpop r31')
    a('\tpop r30')
    a('\tinc r15')
    a('5:\tdec r21')
    a('\tbrne 6b')
    a('\tret')
    a('banner:')
    a('\tldi r30, lo8(s_banner)')
    a('\tldi r31, hi8(s_banner)')
    a('\trcall puts')
    a('\trcall flush')
    a('1:\tlds r16, UCSR0A')
    a('\tsbrs r16, TXC0')
    a('\trjmp 1b')
    a('\tret')
    strings = {
        's_banner': f'RR {build} start v{VERSION}' + (f' inject={INJ_EVERY}' if build == 'inject' else '') +
                    (f' block={P2_CYCLES[build]}' if build in P2_CYCLES else '') + '\\r\\n',
        's_rr': f'RR {build} n=', 's_r': ' r=', 's_b': ' b=', 's_c': ' c=', 's_B': ' B=', 's_C': ' C=',
        's_sb': ' sb=', 's_sc': ' sc=', 's_j9': ' j9=', 's_d': ' d=', 's_f': ' f=', 's_l': ' l=', 's_t': ' t=',
        's_q': ' q=', 's_log': 'RL ', 's_end': 'RL end\\r\\n',
    }
    for k, v in strings.items():
        a(f'{k}:\t.asciz "{v}"')
    return s


# ==== Phase 2: the address question (RAMRIG.md, *The address question*) ==============================================
# fixed:     every cycle reads $003C. /CE stays low and the address never changes (A0-A15 are set once, before the
#            loop); RWB stays high; only PHI2 pulses, and with it /OE through the 74HC00.
# alternate: the cycles read $003B and $003C by turns (odd cycles $3B, even $3C); only A0-A2 change.
# Every read is checked: a block of 16 (fixed) or 32 (alternate) cycles is one loop, each cycle sampling at slot 7
# and checking the previous cycle's sample. When the minute is up, a branch near the block's end (at a slot 5 whose
# slot 6 is free, so no sample is skipped) leaves for L2_DUE, which finishes the block, takes its last sample and
# enters the pause; the pause checks that sample itself, so a line counts every read before it. The misses are counted exactly (a pair cpse/inc), and the bits that read
# wrong kept (sticky), for each address. Per-bit counts aren't kept: one read a cycle leaves four or five spare clocks
# a cycle, which the counts and sticky bits fill.
P2_CYCLES = {'fixed': 16, 'alternate': 32}
P2_BLOCKS = {b: (60_000_000_000 // 500) // n for b, n in P2_CYCLES.items()}   # blocks a minute: 60 s at 500 ns a cycle
P2REG = {'K00': 'r0', 'K3B': 'r6', 'K3C': 'r7', 'TOT0': 'r8', 'TOT1': 'r9', 'TOT2': 'r10', 'TOT3': 'r11',
         'LASTM': 'r12', 'BLR': 'r16', 'BHR': 'r17', 'PEXP': 'r19', 'S0': 'r20', 'S1': 'r21', 'S2': 'r14',
         'S3': 'r15', 'TMP': 'r22', 'STKB': 'r23', 'STKC': 'r24', 'M': 'r25', 'CD0': 'r26', 'CD1': 'r27',
         'CD2': 'r28'}
V2 = dict(TOT=0x0290, LAST=0x0294, BLOCKS=0x0298, CD=0x029C, STKB=0x029F, STKC=0x02A0)


def p2(name):
    return P2REG.get(name, name)


def build_phase2(B, build):
    """The loop: cycle 0 is the last block's last cycle, of which only slot 7 (its sample) is here, the loop's top;
    cycles 1..n are the block. Cycle c samples into S(c mod k) and checks cycle c-1's sample."""
    n = P2_CYCLES[build]
    alt = build == 'alternate'
    k = 4 if alt else 2
    S = ['S0', 'S1', 'S2', 'S3'][:k]
    old = dict(REG)
    REG.update(P2REG)
    UPPER.update({x for x, r_ in P2REG.items() if int(r_[1:]) >= 16})
    # The minute's branch sits at slot 5 of cycle cd (taken, it uses slots 5 and 6, so slot 7's IN PINF is in the
    # due path, never skipped); that cycle's sticky OR moves from slot 5 to its spare slot 6.
    cd = n - (2 if alt else 1)
    due_at = 8 * cd + 5
    try:
        sg = B.seg('LOOP2', 7)
        sg.label('L2_TOP', 7)
        sg.put(7, inp(S[0], 'PINF'), 'the checked read (the last block\'s last cycle)')
        for c in range(1, n + 1):
            b = 8 * c
            a3b = alt and c % 2 == 1
            addr = 0x003B if a3b else 0x003C
            note = f'${addr:04X} R RAM' + (' (A0-A15 set once; they never change)' if not alt else '')
            sg.notes[c] = note
            sg.bus[c] = dict(addr=addr, rw='R', who='RAM', note=note)
            sg.put(b, out('PORTB', 'BLR'))
            if alt:
                sg.put(b + 1, out('PORTA', 'K3B' if a3b else 'K3C'))
            sg.put(b + 4, out('PORTB', 'BHR'))
            if c == 1:
                sg.label('L2_C1', b)
                sg.label('L2_C1S1', b + 1)
            if c < n:
                sg.put(b + 7, inp(S[c % k], 'PINF'), 'the checked read')
            # The previous cycle's sample.
            X = S[(c - 1) % k]
            prev3b = alt and (c - 1) % 2 == 1
            exp = 'K00' if prev3b else 'PEXP'
            stk = 'STKB' if prev3b else 'STKC'
            p0 = (b + 2) if alt else (b + 1)
            sg.put(p0, pair(cpse(X, exp), inc('M')), 'a miss? count it')
            if prev3b:
                if c < n:
                    sg.put(b + 5 + (c == cd), or_(stk, X), 'its bits: $00 expected, so the byte itself')
            else:
                sg.put(p0 + 2 if not alt else b + 5, eor(X, exp), 'the bits that read wrong')
                if c < n:
                    sg.put(b + 5 + (c == cd) if not alt else b + 6, or_(stk, X), 'sticky')
        # The last cycle's sticky bits, one cycle late (fixed: cycle 1; alternate: cycle 2), from a register that keeps
        # them that long.
        last = S[(n - 1) % k]
        last3b = alt and (n - 1) % 2 == 1
        dc = 2 if alt else 1
        sg.put(8 * dc + 6, or_('STKB' if last3b else 'STKC', last), 'the block\'s last sample, sticky')
        sg.put(8 * n + 5, rjmp('L2_TOP'))
        sg.end = 8 * n + 7
        # The block's work, in the spare slots: the misses into the total (M runs freely; the total takes the
        # difference since the last block), and the countdown to the minute's line (24 bits; due on its borrow).
        snap = mov('TMP', 'M')
        snap.live = {'M'}
        sreg = inp('TMP', 'SREG')
        sreg.sreg_bits = C                  # only C, the countdown's borrow, is taken from it
        work = chain([
            snap, sub('TMP', 'LASTM'), add('LASTM', 'TMP'),
            add('TOT0', 'TMP'), adc('TOT1', 'K00'), adc('TOT2', 'K00'), adc('TOT3', 'K00'),
            subi('CD0', 1), sbci('CD1', 0), sbci('CD2', 0),
            sreg, bst('TMP', 0),
        ], 'W')
        snap.allow = {'fix'}
        if sg.at.get(due_at) is not None or sg.at.get(due_at + 1) is None or sg.at.get(due_at + 2) is None:
            raise ValueError('LOOP2: the minute\'s branch needs its slot free and the next one movable')
        moved = sg.at[due_at + 1]           # skipped when the branch is taken: the due path does it
        brts = sg.put(due_at, br('brts', 'L2_DUE', T, after='bst r22, 0'))
        brts.allow = {'W'}                  # its T is the block's work's
        rest = sg.schedule(work, 8 * dc + 7, due_at, 'the block\'s count and countdown')
        if rest:
            raise ValueError(f'LOOP2: {len(rest)} ops of the block\'s work left over: {rest}')
        sg.fill()
        # L2_DUE: the minute is up. The rest of the block from slot 7 of the branch's cycle (so its sample is
        # taken), the OR the branch skipped, the block's last sticky bits and its last sample; then PHI2 falls for
        # cycle 1 and the pause begins. The pause checks that last sample itself, so the line has every read before
        # it.
        dg = B.seg('L2_DUE', due_at + 2)
        dg.label('L2_DUE', due_at + 2)
        for s_ in range(due_at + 2, 8 * n + 8):
            ins = sg.at.get(s_)
            if ins is not None and not (ins.branch and ins.branch[1] == 'L2_TOP') and ins.text != 'nop':
                dg.put(s_, copy.deepcopy(ins))
        dg.put(8 * n + 5, or_('STKB' if last3b else 'STKC', last), 'the block\'s last sample, sticky')
        dg.put(8 * n + 6, copy.deepcopy(moved), 'the OR the branch skipped')
        dg.put(8 * n + 7, inp(S[0], 'PINF'), 'the block\'s last sample, for the pause to check')
        dg.fill()
        dg.raw_tail = [f'\tout {ioa("PORTB")}, {p2("BLR")}\t; LOOP2 c1 s0 [PHI2 falls; the pause begins]',
                       '\tjmp PAUSE2\t; [the pause: untimed]']
        if build == 'fixed':
            sg.notes[1] += ' (A0-A15 = $003C, written once before the loop)'
    finally:
        REG.clear()
        REG.update(old)
    return [sg, dg]


def setregs2(build):
    n = P2_CYCLES[build]
    cd = P2_BLOCKS[build] - 1
    L = ['setregs2:\t; phase 2: the address, the expected bytes, the counts']
    a = L.append
    a('\tclr r0')
    a('\tldi r16, 0x3B')
    a('\tmov r6, r16')
    a('\tldi r16, 0x3C')
    a('\tmov r7, r16')
    a('\tout _SFR_IO_ADDR(PORTA), r7\t; A0-A7 = $3C')
    a('\tout _SFR_IO_ADDR(PORTC), r0\t; A8-A15 = $00: /CE low')
    for r_ in ('r8', 'r9', 'r10', 'r11', 'r12'):
        a(f'\tclr {r_}')
    a(f'\tldi r16, 0x{PB_RWB | PB_PA0:02X}')
    a(f'\tldi r17, 0x{PB_RWB | PB_PA0 | PB_PHI2:02X}')
    a('\tldi r19, 0xC0\t; $3C holds $C0')
    a('\tmov r20, r19\t; the sample before the first: right, so not counted')
    a('\tclr r21\t; the last block\'s last sample, already its wrong bits: none')
    a('\tclr r15')
    a('\tclr r23')
    a('\tclr r24')
    a('\tclr r25')
    a(f'\tldi r26, 0x{cd & 0xFF:02X}\t; blocks to the minute\'s line, less one')
    a(f'\tldi r27, 0x{(cd >> 8) & 0xFF:02X}')
    a(f'\tldi r28, 0x{(cd >> 16) & 0xFF:02X}')
    a('\tret')
    return L


def pause2_code(build):
    """Phase 2's pause: at cycle 1 of a block, after PHI2 fell. The line: blocks, reads, the sticky bits, the
    previous pause, the misses and those since the last line."""
    n = P2_CYCLES[build]
    sh = {16: 4, 32: 5}[n]
    cd0 = P2_BLOCKS[build] - 1
    s = []
    a = s.append
    a('; ==== Phase 2\'s pause: the status line =============================================================')
    a('PAUSE2:')
    a('\tpush r16')
    a('\tpush r17')
    a('\tlds r16, TCNT1L')
    a('\tlds r17, TCNT1H')
    a(f'\tsts 0x{V["T1"]:04X}, r16')
    a(f'\tsts 0x{V["T1"] + 1:04X}, r17')
    # The block's last sample (r20, a read of $3C), which cycle 1 would have checked: checked here, so the line
    # counts it, then set right, so cycle 1 counts nothing when the replay resumes.
    a('\tcpse r20, r19')
    a('\tinc r25')
    a('\teor r20, r19')
    a('\tor r24, r20')
    a('\tmov r20, r19')
    for k in range(2, 30):
        if k not in (16, 17):
            a(f'\tpush r{k}')
    # This block's misses not yet in the total.
    a('\tmov r22, r25')
    a('\tsub r22, r12')
    a('\tadd r12, r22')
    a('\tadd r8, r22')
    a('\tadc r9, r0')
    a('\tadc r10, r0')
    a('\tadc r11, r0')
    for i, r_ in enumerate(('r8', 'r9', 'r10', 'r11')):
        a(f'\tsts 0x{V2["TOT"] + i:04X}, {r_}')
    a(f'\tsts 0x{V2["STKB"]:04X}, r23')
    a(f'\tsts 0x{V2["STKC"]:04X}, r24')
    # Blocks since the last line: (start - 1) - the countdown now, 24 bits.
    a(f'\tldi r16, 0x{cd0 & 0xFF:02X}')
    a(f'\tldi r17, 0x{(cd0 >> 8) & 0xFF:02X}')
    a(f'\tldi r18, 0x{(cd0 >> 16) & 0xFF:02X}')
    a('\tsub r16, r26')
    a('\tsbc r17, r27')
    a('\tsbc r18, r28')
    a(f'\tlds r19, 0x{V2["BLOCKS"]:04X}')
    a('\tadd r19, r16')
    a(f'\tsts 0x{V2["BLOCKS"]:04X}, r19')
    for i, r_ in ((1, 'r17'), (2, 'r18'), (3, 'r0')):
        a(f'\tlds r19, 0x{V2["BLOCKS"] + i:04X}')
        a(f'\tadc r19, {r_}')
        a(f'\tsts 0x{V2["BLOCKS"] + i:04X}, r19')
    # Reads = blocks x cycles a block.
    for i in range(4):
        a(f'\tlds r{2 + i}, 0x{V2["BLOCKS"] + i:04X}')
    a('\tclr r6')
    a('\tclr r7')
    a(f'\tldi r16, {sh}')
    a('1:\tlsl r2')
    a('\trol r3')
    a('\trol r4')
    a('\trol r5')
    a('\trol r6')
    a('\trol r7')
    a('\tdec r16')
    a('\tbrne 1b')
    for i in range(6):
        a(f'\tsts 0x{V["CHK"] + i:04X}, r{2 + i}')
    # New misses since the last line.
    for i in range(4):
        a(f'\tlds r{2 + i}, 0x{V2["TOT"] + i:04X}')
    for i in range(4):
        a(f'\tlds r16, 0x{V2["LAST"] + i:04X}')
        a(f'\t{"sub" if i == 0 else "sbc"} r{2 + i}, r16')
    for i in range(4):
        a(f'\tsts 0x{V["NEW"] + i:04X}, r{2 + i}')
    # The line.
    a("\tldi r16, 'T'")
    a(f'\tsts 0x{V["REASON"]:04X}, r16')
    a('\tlds r16, UCSR0A')
    a('\tori r16, (1<<TXC0)')
    a('\tsts UCSR0A, r16')
    a('\tldi r30, lo8(s_rr)')
    a('\tldi r31, hi8(s_rr)')
    a('\trcall puts')
    a(f'\tldi r26, 0x{V2["BLOCKS"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V2["BLOCKS"] >> 8:02X}')
    a('\trcall putu32')
    a('\tldi r30, lo8(s_r)')
    a('\tldi r31, hi8(s_r)')
    a('\trcall puts')
    a(f'\tldi r26, 0x{V["CHK"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["CHK"] >> 8:02X}')
    a('\trcall putu48')
    for var, fld in (('STKB', 's_sb'), ('STKC', 's_sc')):
        a(f'\tldi r30, lo8({fld})')
        a(f'\tldi r31, hi8({fld})')
        a('\trcall puts')
        a(f'\tlds r20, 0x{V2[var]:04X}')
        a('\trcall puthex')
    a('\tldi r30, lo8(s_t)')
    a('\tldi r31, hi8(s_t)')
    a('\trcall puts')
    a(f'\tlds r16, 0x{V["PAUSEUS"]:04X}')
    a(f'\tlds r17, 0x{V["PAUSEUS"] + 1:04X}')
    a(f'\tsts 0x{V["NUM"]:04X}, r16')
    a(f'\tsts 0x{V["NUM"] + 1:04X}, r17')
    a(f'\tsts 0x{V["NUM"] + 2:04X}, r0')
    a(f'\tsts 0x{V["NUM"] + 3:04X}, r0')
    a(f'\tldi r26, 0x{V["NUM"] & 0xFF:02X}')
    a(f'\tldi r27, 0x{V["NUM"] >> 8:02X}')
    a('\trcall putu32')
    a('\tldi r30, lo8(s_q)')
    a('\tldi r31, hi8(s_q)')
    a('\trcall puts')
    a("\tldi r20, 'T'")
    a('\trcall putc')
    for var, fld in (('TOT', 's_c'), ('NEW', 's_d')):
        a(f'\tldi r30, lo8({fld})')
        a(f'\tldi r31, hi8({fld})')
        a('\trcall puts')
        addr = V2[var] if var == 'TOT' else V['NEW']
        a(f'\tldi r26, 0x{addr & 0xFF:02X}')
        a(f'\tldi r27, 0x{addr >> 8:02X}')
        a('\trcall putu32')
    a("\tldi r20, 13")
    a('\trcall putc')
    a("\tldi r20, 10")
    a('\trcall putc')
    for i in range(4):
        a(f'\tlds r16, 0x{V2["TOT"] + i:04X}')
        a(f'\tsts 0x{V2["LAST"] + i:04X}, r16')
    a('\trcall flush')
    a('1:\tlds r16, UCSR0A')
    a('\tsbrs r16, TXC0')
    a('\trjmp 1b')
    for k in range(29, 1, -1):
        if k not in (16, 17):
            a(f'\tpop r{k}')
    a(f'\tlds r8, 0x{V2["TOT"]:04X}\t; the total, with this block\'s misses in')
    a(f'\tlds r9, 0x{V2["TOT"] + 1:04X}')
    a(f'\tlds r10, 0x{V2["TOT"] + 2:04X}')
    a(f'\tlds r11, 0x{V2["TOT"] + 3:04X}')
    a('\tmov r12, r25\t; and M taken in')
    a(f'\tldi r26, 0x{cd0 & 0xFF:02X}\t; the countdown back')
    a(f'\tldi r27, 0x{(cd0 >> 8) & 0xFF:02X}')
    a(f'\tldi r28, 0x{(cd0 >> 16) & 0xFF:02X}')
    a('\tlds r16, TCNT1L')
    a('\tlds r17, TCNT1H')
    a(f'\tlds r0, 0x{V["T1"]:04X}')
    a('\tsub r16, r0')
    a(f'\tlds r0, 0x{V["T1"] + 1:04X}')
    a('\tsbc r17, r0')
    a('\tclr r0')
    a('\tlsr r17')
    a('\tror r16')
    a(f'\tsts 0x{V["PAUSEUS"]:04X}, r16')
    a(f'\tsts 0x{V["PAUSEUS"] + 1:04X}, r17')
    a('\tpop r17')
    a('\tpop r16')
    a('\tclt\t; the line is out')
    a('\tjmp L2_C1S1')
    a('')
    s += helpers(build)
    return s


# ==== Output ===========================================================================================================
def loop_bytes():
    rom = busmodel.load_rom()
    L = busmodel.labels()
    load, size = L['__LOOP_LOAD__'], L['__LOOP_SIZE__']
    return rom[load - 0x8000:load - 0x8000 + size]


def emit(build, layout, extra=()):
    lines = ['; ramrig.S: the RAMRIG firmware, build ' + build + ', written by gen.py (RAMRIG.md, *The firmware*).',
             '; Author: A.C. Wright. Do not edit: change gen.py and run it again.',
             ';',
             '; The registers:']
    for k, v in REG.items():
        if ROLE.get(k):
            lines.append(f';   {v:4s} {k:4s} {ROLE[k]}')
    lines += ['', '#include <avr/io.h>', '', '\t.section .text', '\t.global main', 'main:', '\tjmp reset', '']
    for sg in layout:
        lines.append(f'; ---- {sg.name} ' + '-' * (100 - len(sg.name)))
        lines.extend(sg.lines())
        lines.append('')
    lines.extend(extra)
    lines.extend(untimed(build, loop_bytes()))
    return '\n'.join(lines) + '\n'


def build_map(B):
    m = {'segments': {}, 'labels': {}}
    for sg in B.segs:
        m['segments'][sg.name] = {'start': sg.start, 'end': sg.end,
                                  'bus': {str(c): v for c, v in sg.bus.items()}}
        for s, labs in sg.labels.items():
            for lab in labs:
                m['labels'][lab] = {'segment': sg.name, 'cycle': s // 8, 'slot': s % 8}
    return m


def generate(build):
    B = Build(build)
    if build in ('normal', 'inject'):
        layout, pieces = build_replay(B, build == 'inject')
        finish_miss_paths(B, layout, pieces)
        build_tail(B, layout)
        if build == 'inject':
            build_inject_head(B, layout)
        for sg in B.segs:                    # every segment's flag chains and branches, on its own
            check_chains(sg)
        text = emit(build, layout)
    else:
        layout = build_phase2(B, build)
        for sg in B.segs:
            check_chains(sg)
        text = emit(build, layout)
    params = {'build': build, 'version': VERSION, 'V': V, 'H3B': H3B, 'H3C': H3C, 'QPAGE': QPAGE, 'LOG': LOG,
              'LOGEND': LOGEND, 'IO': IO, 'F_DUE': F_DUE, 'F_INJ': F_INJ, 'PASSES_PER_LINE': PASSES_PER_LINE,
              'INJ_EVERY': INJ_EVERY, 'INJ_PAGE': INJ_PAGE, 'REG': REG, 'PB': {'PHI2': PB_PHI2, 'RWB': PB_RWB,
              'PA0': PB_PA0, 'LED': PB_LED}, 'P2': {'cycles': P2_CYCLES.get(build), 'blocks': P2_BLOCKS.get(build),
              'REG': P2REG, 'V': V2}}
    return text, build_map(B), params


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', default='normal', choices=['normal', 'inject', 'fixed', 'alternate'])
    ap.add_argument('--out')
    a = ap.parse_args()
    text, m, params = generate(a.build)
    out_ = a.out or os.path.join(HERE, 'build', a.build, 'ramrig.S')
    os.makedirs(os.path.dirname(out_), exist_ok=True)
    open(out_, 'w').write(text)
    json.dump({'map': m, 'params': params}, open(os.path.join(os.path.dirname(out_), 'ramrig.map.json'), 'w'),
              indent=1)
    print(f'{out_}: {text.count(chr(10))} lines')


if __name__ == '__main__':
    main()
