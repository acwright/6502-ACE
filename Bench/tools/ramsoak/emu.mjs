// emu.mjs: start AC6502-EMULATOR headless with the soak ROM and drive it over its JSON-RPC debug protocol
// (AC6502-EMULATOR docs/DEBUG-PROTOCOL.md). Used by prove.mjs; the emulator itself is not changed.
import { spawn } from 'node:child_process'
import { mkdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const EMULATOR = process.env.RAMSOAK_EMULATOR ?? process.env.EMULATOR_DIR ?? null   // the path to a built AC6502-EMULATOR checkout (npm run build:cli)

// The machine RAMSOAK.md names: the target's slots, empty but for the video card, at 2 MHz.
export const RUN_ARGS = ['--headless', '--vdp', 'picovdp', '--console', 'video', '--freq', '2',
  '--empty', 'ram1,ram2,rtc,storage,serial,via,sound']

// The emulator's session file (its port and token) goes in build/, not ~/.6502, so a run touches nothing outside here.
const HOME = join(dirname(fileURLToPath(import.meta.url)), 'build', 'emu-session')

export async function startEmulator(rom, { home = HOME, port = 49000 + (process.pid % 1000) } = {}) {
  mkdirSync(home, { recursive: true })
  const token = 'ramsoak' + Date.now().toString(16)
  if (!EMULATOR) throw new Error('set RAMSOAK_EMULATOR or EMULATOR_DIR to the path to a built AC6502-EMULATOR checkout')
  const args = [join(EMULATOR, 'out', 'cli', 'index.js'), 'run', ...RUN_ARGS, '--rom', rom,
    '--debug', '--debug-port', String(port), '--debug-token', token, '--pause', '--quiet']
  const child = spawn(process.execPath, args, { env: { ...process.env, SIXTY5O2_HOME: home }, stdio: ['ignore', 'pipe', 'pipe'] })
  let log = ''
  child.stdout.on('data', (d) => { log += d })
  child.stderr.on('data', (d) => { log += d })
  const emu = new Emu(port, token, child, () => log)
  for (let i = 0; i < 100; i++) {
    try { await emu.call('session.info'); return emu } catch { await new Promise((r) => setTimeout(r, 100)) }
    if (child.exitCode !== null) break
  }
  child.kill()
  throw new Error('the emulator did not start:\n' + log)
}

export class Emu {
  constructor(port, token, child, log) { this.port = port; this.token = token; this.child = child; this.log = log; this.id = 0 }

  async call(method, params = {}) {
    const res = await fetch(`http://127.0.0.1:${this.port}/rpc`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${this.token}` },
      body: JSON.stringify({ jsonrpc: '2.0', id: ++this.id, method, params }),
      signal: AbortSignal.timeout(280000),
    })
    const j = await res.json()
    if (j.error) throw new Error(`${method}: ${j.error.message}`)
    return j.result
  }

  async read(address, length = 1, space = 'cpu') {
    const r = await this.call('mem.read', { space, address, length })
    return [...Buffer.from(r.data, 'base64')]
  }
  async write(address, bytes, space = 'cpu') { return this.call('mem.write', { space, address, data: bytes }) }
  async regs() { const r = await this.call('reg.get'); return r.registers ?? r }
  async screen() { return (await this.call('screen.text')).lines }
  async png() { return Buffer.from((await this.call('screen.png')).data, 'base64') }

  // Run until PC reaches address, `times` times over (a breakpoint with an ignore count), and return the stop.
  async runTo(address, times = 1, timeoutMs = 270000) {
    // A breakpoint on the instruction the machine is stopped at counts as a hit at once: step off it first.
    if ((await this.regs()).PC === address) await this.call('exec.step')
    await this.call('bp.clear')
    await this.call('bp.set', { address, ignoreCount: times - 1 })
    await this.call('exec.run', { mode: 'turbo' })
    const w = await this.call('wait.for', { stopped: true, timeoutMs })
    await this.call('bp.clear')
    if (!w.matched) throw new Error(`runTo ${address.toString(16)}: not reached in ${timeoutMs} ms`)
    return w
  }

  // Run until a breakpoint with a condition fires once.
  async runToWhen(address, condition, timeoutMs = 270000) {
    if ((await this.regs()).PC === address) await this.call('exec.step')
    await this.call('bp.clear')
    await this.call('bp.set', { address, condition })
    await this.call('exec.run', { mode: 'turbo' })
    const w = await this.call('wait.for', { stopped: true, timeoutMs })
    await this.call('bp.clear')
    if (!w.matched) throw new Error(`runToWhen ${address.toString(16)} ${condition}: not reached`)
    return w
  }

  async stop() {
    try { await this.call('session.shutdown') } catch { /* gone already */ }
    await new Promise((r) => { if (this.child.exitCode !== null) r(); else { this.child.on('exit', r); setTimeout(() => { this.child.kill(); r() }, 3000) } })
  }
}

export function readLabels(path) {
  const out = {}
  for (const line of readFileSync(path, 'utf8').split('\n')) {
    const m = line.match(/^al ([0-9A-F]+) \.(\S+)$/)
    if (m && !m[2].startsWith('@')) out[m[2]] = parseInt(m[1], 16)
  }
  return out
}
