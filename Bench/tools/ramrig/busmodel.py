#!/usr/bin/env python3
"""busmodel.py: the bus the RAM (U7) sees while the W65C02S runs scoperom.bin's loop (RAMRIG.md, *The bus it
replays*). Author: A.C. Wright.

    python3 busmodel.py --validate          every Harte case for the loop's 18 opcodes, cycle for cycle
    python3 busmodel.py --trace 2           a summary of two passes from Pass

The model covers only the opcodes the loop and its miss paths use (OPCODES). Each instruction produces its bus cycles,
dummy cycles included, as Tom Harte's per-cycle W65C02S records list them
(AC6502-EMULATOR/test-suites/harte/<opcode>.json). validate() checks every case of every one of those opcodes: each
cycle's address, value and read/write, then the final registers, flags and memory.

The loop's bus (LoopBus) maps the ACE as U7 sees it: RAM $0000-$7FFF, the VIA at $9400 (ORB, ORA), and the ROM.
  rom='ace'  the 6502 on the ACE: scoperom.bin at $8000-$FFFF (the IO space under $A000 reads as the image's $FF);
  rom='rig'  the rig's "ROM": the Mega supplies the page number on lda ($3B),y's data read, whatever the page, and the
             identity table on cmp/eor Ident,x. The two agree on every read the loop can make unless a wrong pointer
             byte lands outside pages $C0-$FE, or on $FFFA-$FFFF (RAMRIG.md, *The firmware*, as built).
Faults: a FaultPlan returns an XOR mask for the k-th RAM read of an address since the trace began, the same rule the
proof's faulty SRAM applies, so the model and the rig take the same paths.
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPEROM = os.path.join(HERE, '..', 'scoperom')
# AC6502-EMULATOR: the path to a built AC6502-EMULATOR checkout (npm run build:cli), from RAMRIG_EMULATOR or EMULATOR_DIR
_EMU = os.environ.get('RAMRIG_EMULATOR') or os.environ.get('EMULATOR_DIR') or ''
HARTE = os.path.join(_EMU, 'test-suites', 'harte')

# The opcodes in scoperom.asm's loop (Pass .. bra Next), read from build/scoperom.lst.
OPCODES = {0xA2: 'ldx #', 0x86: 'stx zp', 0xA0: 'ldy #', 0xB1: 'lda (zp),y', 0xDD: 'cmp abs,x', 0x80: 'bra',
           0xD0: 'bne', 0xC8: 'iny', 0xE8: 'inx', 0xE0: 'cpx #', 0x9C: 'stz abs', 0x5D: 'eor abs,x', 0x89: 'bit #',
           0x49: 'eor #', 0x2D: 'and abs', 0x8D: 'sta abs', 0xA9: 'lda #', 0x3A: 'dec a'}

N, V, B, D, I, Z, C = 0x80, 0x40, 0x10, 0x08, 0x04, 0x02, 0x01


class Unsupported(Exception):
    pass


class W65C02:
    """The registers and the opcodes above. bus.read(addr, ctx) returns a byte; bus.write(addr, value). Every access
    is appended to self.cycles as (addr, value, 'read'|'write', ctx)."""

    def __init__(self, bus):
        self.bus = bus
        self.a = self.x = self.y = 0
        self.s = 0xFF
        self.p = 0x24
        self.pc = 0
        self.cycles = []

    def rd(self, addr, ctx=None):
        addr &= 0xFFFF
        v = self.bus.read(addr, ctx) & 0xFF
        self.cycles.append((addr, v, 'read', ctx, getattr(self.bus, 'last', None)))
        return v

    def wr(self, addr, v, ctx=None):
        addr &= 0xFFFF
        v &= 0xFF
        self.bus.write(addr, v, ctx)
        self.cycles.append((addr, v, 'write', ctx, getattr(self.bus, 'last', None)))

    def nz(self, v):
        self.p = (self.p & ~(N | Z)) | (v & N) | (0 if v else Z)
        return v

    def compare(self, r, m):
        t = (r - m) & 0x1FF
        self.p = (self.p & ~(N | Z | C)) | (t & N) | (0 if t & 0xFF else Z) | (C if r >= m else 0)

    def fetch(self):
        v = self.rd(self.pc, 'fetch')
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def branch(self, take):
        off = self.fetch()
        if not take:
            return
        off = off - 256 if off & 0x80 else off
        self.rd(self.pc, 'dummy')                               # the taken branch's dummy read: the next instruction
        t = (self.pc + off) & 0xFFFF
        if (t & 0xFF00) != (self.pc & 0xFF00):
            self.rd((self.pc & 0xFF00) | (t & 0xFF), 'dummy')   # a page crossed: the uncorrected address
        self.pc = t

    def abs_x(self):
        lo = self.fetch()
        hi = self.fetch()
        base = (hi << 8) | lo
        ea = (base + self.x) & 0xFFFF
        if (ea & 0xFF00) != (base & 0xFF00):
            self.rd((self.pc - 1) & 0xFFFF, 'dummy')            # a page crossed: the operand's last byte again
        return ea

    def step(self):
        """One instruction. Returns its cycles (and leaves them in self.cycles)."""
        self.cycles = []
        start = self.pc
        op = self.fetch()
        if op == 0xA2:                                          # ldx #
            self.x = self.nz(self.fetch())
        elif op == 0xA0:                                        # ldy #
            self.y = self.nz(self.fetch())
        elif op == 0xA9:                                        # lda #
            self.a = self.nz(self.fetch())
        elif op == 0x86:                                        # stx zp
            zp = self.fetch()
            self.wr(zp, self.x, 'data')
        elif op == 0xB1:                                        # lda (zp),y
            zp = self.fetch()
            lo = self.rd(zp, 'ptr_lo')
            hi = self.rd((zp + 1) & 0xFF, 'ptr_hi')
            base = (hi << 8) | lo
            ea = (base + self.y) & 0xFFFF
            if (ea & 0xFF00) != (base & 0xFF00):
                self.rd((self.pc - 1) & 0xFFFF, 'dummy')        # a page crossed: the operand byte again
            self.a = self.nz(self.rd(ea, 'ea'))
        elif op == 0xDD:                                        # cmp abs,x
            ea = self.abs_x()
            self.compare(self.a, self.rd(ea, 'ident'))
        elif op == 0x5D:                                        # eor abs,x
            ea = self.abs_x()
            self.a = self.nz(self.a ^ self.rd(ea, 'ident'))
        elif op == 0x2D:                                        # and abs
            lo = self.fetch()
            hi = self.fetch()
            self.a = self.nz(self.a & self.rd((hi << 8) | lo, 'data'))
        elif op == 0x9C:                                        # stz abs
            lo = self.fetch()
            hi = self.fetch()
            self.wr((hi << 8) | lo, 0, 'data')
        elif op == 0x8D:                                        # sta abs
            lo = self.fetch()
            hi = self.fetch()
            self.wr((hi << 8) | lo, self.a, 'data')
        elif op == 0x80:                                        # bra
            self.branch(True)
        elif op == 0xD0:                                        # bne
            self.branch(not (self.p & Z))
        elif op == 0xC8:                                        # iny
            self.rd(self.pc, 'dummy')
            self.y = self.nz((self.y + 1) & 0xFF)
        elif op == 0xE8:                                        # inx
            self.rd(self.pc, 'dummy')
            self.x = self.nz((self.x + 1) & 0xFF)
        elif op == 0x3A:                                        # dec a
            self.rd(self.pc, 'dummy')
            self.a = self.nz((self.a - 1) & 0xFF)
        elif op == 0xE0:                                        # cpx #
            self.compare(self.x, self.fetch())
        elif op == 0x49:                                        # eor #
            self.a = self.nz(self.a ^ self.fetch())
        elif op == 0x89:                                        # bit # (65C02: Z only)
            m = self.fetch()
            self.p = (self.p & ~Z) | (0 if self.a & m else Z)
        else:
            raise Unsupported(f'opcode ${op:02X} at ${start:04X} is not in the model')
        return self.cycles


# ==== Harte validation =================================================================================================
class FlatBus:
    def __init__(self, ram):
        self.m = dict(ram)

    def read(self, addr, ctx):
        return self.m.get(addr, 0)

    def write(self, addr, v, ctx):
        self.m[addr] = v


def validate(opcodes=OPCODES, harte=HARTE, log=print):
    """Every case of every opcode: cycles, then the final state. Returns (cases, failures)."""
    if not _EMU:
        raise SystemExit('set RAMRIG_EMULATOR or EMULATOR_DIR to the path to an AC6502-EMULATOR checkout, for its test-suites/harte/')
    total = fails = 0
    per = {}
    for op in sorted(opcodes):
        path = os.path.join(harte, f'{op:02x}.json')
        cases = json.load(open(path))
        bad = 0
        for c in cases:
            i, f = c['initial'], c['final']
            bus = FlatBus(i['ram'])
            cpu = W65C02(bus)
            cpu.pc, cpu.s, cpu.a, cpu.x, cpu.y, cpu.p = i['pc'], i['s'], i['a'], i['x'], i['y'], i['p']
            got = [[a, v, rw] for a, v, rw, _, _ in cpu.step()]
            ok = got == c['cycles']
            ok = ok and (cpu.pc, cpu.s, cpu.a, cpu.x, cpu.y, cpu.p) == (f['pc'], f['s'], f['a'], f['x'], f['y'], f['p'])
            ok = ok and all(bus.m.get(a, 0) == v for a, v in f['ram'])
            if not ok:
                bad += 1
                if bad <= 3:
                    log(f'  ${op:02X} {c["name"]}: expected {c["cycles"]}, got {got}')
        per[op] = (len(cases), bad)
        total += len(cases)
        fails += bad
    return total, fails, per


# ==== The loop's bus ===================================================================================================
VIA_ORB, VIA_ORA, VIA_DDRB, VIA_DDRA = 0x9400, 0x9401, 0x9402, 0x9403


def load_rom():
    return open(os.path.join(SCOPEROM, 'scoperom.bin'), 'rb').read()


def labels():
    out = {}
    for line in open(os.path.join(SCOPEROM, 'build', 'scoperom.lbl')):
        _, a, name = line.split()
        out[name.lstrip('.')] = int(a, 16)
    return out


def garbage(addr):
    """The RAM's power-on contents where nothing is written: a fixed pseudo-random byte per address (the proof's SRAM
    model uses the same function)."""
    x = (addr * 0x9E3779B1 + 0x7F4A7C15) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x2C1B3C6D) & 0xFFFFFFFF
    x ^= x >> 12
    return x & 0xFF


def initial_ram(rom=None):
    """U7 as the reset code leaves it: the loop at $0200-$024F, $3B = $00, $3C = $C0; the rest power-on garbage."""
    rom = rom or load_rom()
    L = labels()
    ram = bytearray(garbage(a) for a in range(0x8000))
    load, run, size = L['__LOOP_LOAD__'], L['__LOOP_RUN__'], L['__LOOP_SIZE__']
    ram[run:run + size] = rom[load - 0x8000:load - 0x8000 + size]
    ram[0x3B] = 0x00
    ram[0x3C] = 0xC0
    return ram


class FaultPlan:
    """XOR masks on RAM reads: {(addr, k): mask} for the k-th read (from 1) of addr since the trace began."""

    def __init__(self, faults=None):
        self.faults = dict(faults or {})
        self.count = {}

    def mask(self, addr):
        k = self.count.get(addr, 0) + 1
        self.count[addr] = k
        return self.faults.get((addr, k), 0)


class LoopBus:
    def __init__(self, rom_mode='rig', rom=None, ram=None, faults=None):
        self.rom = rom or load_rom()
        self.ram = ram if ram is not None else initial_ram(self.rom)
        self.mode = rom_mode
        self.orb = 0xFF                                         # the VIA as the reset code leaves it: all high
        self.ora = 0xFF
        self.faults = faults or FaultPlan()
        self.last = None                                        # the last access: (driver, mask)

    def driver(self, addr, rw):
        if rw == 'write':
            return 'CPU'
        if addr < 0x8000:
            return 'RAM'
        if 0x9400 <= addr <= 0x940F and self.mode == 'ace':
            return 'VIA'
        if addr in (VIA_ORB, VIA_ORA):
            return 'VIA'
        return 'ROM'

    def read(self, addr, ctx):
        if addr < 0x8000:
            m = self.faults.mask(addr)
            self.last = ('RAM', m)
            return self.ram[addr] ^ m
        self.last = ('MEGA', 0)
        if self.mode == 'rig':
            if ctx == 'ea':
                return addr >> 8                                # the rig drives the page number it put on A8-A15
            if addr == VIA_ORB:
                return self.orb
            if addr == VIA_ORA:
                return self.ora
            if (addr >> 8) == 0xBF:
                return addr & 0xFF                              # the identity table
            return self.rom[addr - 0x8000]
        if addr == VIA_ORB:
            return self.orb
        if addr == VIA_ORA:
            return self.ora
        return self.rom[addr - 0x8000]

    def write(self, addr, v, ctx):
        self.last = ('MEGA', 0)
        if addr < 0x8000:
            self.ram[addr] = v
        elif addr == VIA_ORB:
            self.orb = v
        elif addr == VIA_ORA:
            self.ora = v


class Cycle:
    __slots__ = ('n', 'addr', 'rw', 'data', 'who', 'pc', 'op', 'k', 'ctx', 'mask', 'x', 'y', 'orb', 'passno')

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    def __repr__(self):
        return (f'#{self.n} ${self.addr:04X} {"R" if self.rw == "read" else "W"} ${self.data:02X} {self.who}'
                f' (pc ${self.pc:04X} {OPCODES.get(self.op, "?")} c{self.k})')


def trace(passes=2, rom_mode='rig', faults=None, max_cycles=None, rom=None, ram=None, on_pass=None):
    """Run the loop from Pass with the RAM as the reset code leaves it. Yields a Cycle per bus cycle until `passes`
    passes are complete (a pass ends as the next Pass begins). Each cycle carries X and Y as its instruction began,
    the VIA's ORB after the instruction, and the pass it belongs to (from 1)."""
    L = labels()
    bus = LoopBus(rom_mode, rom=rom, ram=ram, faults=faults)
    cpu = W65C02(bus)
    cpu.pc = L['Pass']
    cpu.s, cpu.p = 0xFF, 0x24 | I
    n = 0
    done = 0
    while True:
        if cpu.pc == L['Pass']:
            if done == passes:
                return
            if on_pass:
                on_pass(done, n)
            done += 1
        pc = cpu.pc
        x, y = cpu.x, cpu.y
        cyc = cpu.step()
        op = bus.ram[pc] if pc < 0x8000 else bus.rom[pc - 0x8000]
        for k, (a, v, rw, ctx, last) in enumerate(cyc):
            who = bus.driver(a, rw)
            mask = last[1] if (last and rw == 'read') else 0
            n += 1
            yield Cycle(n=n, addr=a, rw=rw, data=v, who=who, pc=pc, op=op, k=k + 1, ctx=ctx, mask=mask,
                        x=x, y=y, orb=bus.orb, passno=done)
            if max_cycles and n >= max_cycles:
                return


# ==== The instruction flow, against AC6502-EMULATOR (RAMRIG.md, *The proof before any chip*) ===========================
EMULATOR = _EMU


class Emu:
    """AC6502-EMULATOR headless with a ROM, driven over its JSON-RPC debug protocol (docs/DEBUG-PROTOCOL.md), as
    scoperom/prove.mjs drives it. The emulator itself is not changed."""

    def __init__(self, rom, freq=2):
        import secrets, subprocess, time, urllib.request
        self.urllib = urllib.request
        home = os.path.join(HERE, 'build', 'emu-session')
        os.makedirs(home, exist_ok=True)
        self.port = 49500 + os.getpid() % 400
        self.token = 'ramrig' + secrets.token_hex(6)
        if not EMULATOR:
            raise SystemExit('set RAMRIG_EMULATOR or EMULATOR_DIR to the path to a built AC6502-EMULATOR checkout')
        args = ['node', os.path.join(EMULATOR, 'out', 'cli', 'index.js'), 'run', '--headless', '--vdp', 'picovdp',
                '--console', 'video', '--freq', str(freq), '--rom', rom, '--debug', '--debug-port', str(self.port),
                '--debug-token', self.token, '--pause', '--quiet']
        env = dict(os.environ, SIXTY5O2_HOME=home)
        self.child = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.id = 0
        for _ in range(150):
            try:
                self.call('session.info')
                return
            except Exception:
                time.sleep(0.1)
        self.child.kill()
        raise RuntimeError('the emulator did not start')

    def call(self, method, params=None):
        self.id += 1
        body = json.dumps({'jsonrpc': '2.0', 'id': self.id, 'method': method, 'params': params or {}}).encode()
        req = self.urllib.Request(f'http://127.0.0.1:{self.port}/rpc', data=body, method='POST',
                                  headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {self.token}'})
        with self.urllib.urlopen(req, timeout=280) as r:
            j = json.loads(r.read())
        if 'error' in j:
            raise RuntimeError(f'{method}: {j["error"].get("message")}')
        return j['result']

    def read(self, addr, n):
        import base64
        return base64.b64decode(self.call('mem.read', {'space': 'cpu', 'address': addr, 'length': n})['data'])

    def run_to(self, addr, condition=None):
        st = self.call('exec.state')
        if st['registers']['PC'] == addr:
            self.call('exec.step')
        self.call('bp.clear')
        self.call('bp.set', dict(address=addr, **({'condition': condition} if condition else {})))
        self.call('exec.run', {'mode': 'turbo'})
        w = self.call('wait.for', {'stopped': True, 'timeoutMs': 120000})
        self.call('bp.clear')
        if not w.get('matched'):
            raise RuntimeError(f'${addr:04X} not reached')
        return w

    def stop(self):
        try:
            self.call('session.shutdown')
        except Exception:
            pass
        try:
            self.child.wait(timeout=5)
        except Exception:
            self.child.kill()


def model_at(emu, rom):
    """A model CPU in the emulator's state: its registers and its RAM, the ROM image as the ACE maps it."""
    r = emu.call('exec.state')['registers']
    ram = bytearray(emu.read(0, 0x8000))
    bus = LoopBus('ace', rom=rom, ram=ram)
    bus.orb = emu.read(VIA_ORB, 1)[0]
    bus.ora = emu.read(VIA_ORA, 1)[0]
    cpu = W65C02(bus)
    cpu.pc, cpu.a, cpu.x, cpu.y, cpu.s, cpu.p = r['PC'], r['A'], r['X'], r['Y'], r['SP'], r['P']
    return cpu


def step_compare(emu, cpu, count, what):
    """Single-step the emulator `count` instructions beside the model: PC, A, X, Y and each instruction's cycles."""
    c0 = emu.call('exec.state')['cycles']
    bad = []
    for i in range(count):
        n = len(cpu.step())
        st = emu.call('exec.step')
        r = st['registers']
        got = (r['PC'], r['A'], r['X'], r['Y'], st['cycles'] - c0)
        want = (cpu.pc, cpu.a, cpu.x, cpu.y, n)
        c0 = st['cycles']
        if got != want:
            bad.append(f'{what}, instruction {i + 1}: emulator PC ${got[0]:04X} A ${got[1]:02X} X ${got[2]:02X} '
                       f'Y ${got[3]:02X} {got[4]} cycles; model PC ${want[0]:04X} A ${want[1]:02X} X ${want[2]:02X} '
                       f'Y ${want[3]:02X} {want[4]} cycles')
            break
    return bad


def emucheck(log=print):
    """The instruction flow of scoperom.bin (two passes) and scoperom-fake.bin (its D5 and D4 miss paths) in
    AC6502-EMULATOR against the model. Returns a list of (ok, text)."""
    L = labels()
    out = []
    rom = load_rom()
    emu = Emu(os.path.join(SCOPEROM, 'scoperom.bin'))
    try:
        emu.run_to(L['Pass'])
        cpu = model_at(emu, rom)
        bad = step_compare(emu, cpu, 3000, 'from the first Pass')
        out.append((not bad, 'scoperom.bin from reset\'s jump to Pass: 3,000 instructions single-stepped (the pass start, '
                    'the reference read and its pulse, page $C0 and the change to $C1): PC, A, X, Y and cycles agree'
                    + ('' if not bad else ' — ' + bad[0])))
        # Every stop at the loop's labels over two whole passes: the label, the cycles since the first Pass, A, X, Y.
        names = ['Pass', 'Page', 'Strobe', 'Miss', 'ProbeMiss', 'Rise', 'RiseStore']
        emu.call('exec.step')
        emu.run_to(L['Pass'])
        cpu = model_at(emu, rom)
        c0 = emu.call('exec.state')['cycles']
        emu.call('bp.clear')
        for nm in names:
            emu.call('bp.set', {'address': L[nm]})
        stops_e = []
        model_stops = []
        ncyc = 0
        addrs = {L[nm]: nm for nm in names}
        passes = 0
        first = True
        while passes < 2 or (cpu.pc != L['Pass']):
            if cpu.pc in addrs and not first:
                model_stops.append((addrs[cpu.pc], ncyc, cpu.a, cpu.x, cpu.y))
                if cpu.pc == L['Pass']:
                    passes += 1
                    if passes == 2:
                        break
            first = False
            ncyc += len(cpu.step())
        while len(stops_e) < len(model_stops):
            st = emu.call('exec.step')
            emu.call('exec.run', {'mode': 'turbo'})
            w = emu.call('wait.for', {'stopped': True, 'timeoutMs': 60000})
            r = w['registers']
            stops_e.append((addrs.get(r['PC'], f'${r["PC"]:04X}'), w['cycles'] - c0, r['A'], r['X'], r['Y']))
        emu.call('bp.clear')
        same = stops_e == model_stops
        diff = next((f'stop {i + 1}: emulator {e}, model {m}' for i, (e, m) in enumerate(zip(stops_e, model_stops))
                     if e != m), '')
        out.append((same, f'scoperom.bin, two whole passes: {len(model_stops)} stops at {", ".join(names)} agree in '
                    f'label, cycle count since the first Pass, A, X and Y ({model_stops[-1][1]:,} cycles)'
                    + ('' if same else ' — ' + diff)))
        # The pass wrap: from the last page's start through the next pass's reference read.
        emu.run_to(L['Page'], 'X == $FE')
        cpu = model_at(emu, rom)
        bad = step_compare(emu, cpu, 1400, 'the pass wrap')
        out.append((not bad, 'scoperom.bin, the pass wrap: 1,400 instructions from page $FE\'s start through bra Pass, '
                    'the next pass\'s reference read and its pulse agree' + ('' if not bad else ' — ' + bad[0])))
    finally:
        emu.stop()
    fake = os.path.join(SCOPEROM, 'scoperom-fake.bin')
    fakerom = open(fake, "rb").read()
    emu = Emu(fake)
    try:
        emu.run_to(L['Pass'])
        for cond, what, n in (('X == $D7 && Y == $7F', 'the D5 miss at $D7/Y $80 (the probed-bit path)', 140),
                              ('X == $E3 && Y == $3F', 'the D4 miss at $E3/Y $40 (the other-bit path)', 60)):
            emu.run_to(L['Read'], cond)
            cpu = model_at(emu, fakerom)
            bad = step_compare(emu, cpu, n, what)
            out.append((not bad, f'scoperom-fake.bin, {what}: {n} instructions single-stepped from the read before it '
                        'agree' + ('' if not bad else ' — ' + bad[0])))
    finally:
        emu.stop()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--validate', action='store_true')
    ap.add_argument('--trace', type=int, default=0)
    ap.add_argument('--emucheck', action='store_true')
    a = ap.parse_args()
    if a.emucheck:
        res = emucheck()
        for ok, t in res:
            print(('pass: ' if ok else 'FAIL: ') + t)
        sys.exit(0 if all(ok for ok, _ in res) else 1)
    if a.validate:
        total, fails, per = validate()
        for op, (n, bad) in per.items():
            print(f'${op:02X} {OPCODES[op]:12s} {n} cases, {bad} failed')
        print(f'{total} cases, {fails} failed')
        sys.exit(1 if fails else 0)
    if a.trace:
        n = 0
        counts = {}
        for c in trace(a.trace):
            n += 1
            counts[c.who] = counts.get(c.who, 0) + 1
        print(f'{n} cycles in {a.trace} passes ({n // a.trace} a pass): {counts}')


if __name__ == '__main__':
    main()
