#!/usr/bin/env node
// The bench session's serial tool (2026-11-21). Holds the ACE's serial port open for the whole session, logs every
// byte with its time, and takes commands from other shells.
//
//   node p15.mjs serve [--port PATH]   hold the port (ACE_PORT, or the first /dev/cu.usbserial-*); log to logs/
//   node p15.mjs send BYTES            send exactly these bytes, nothing added. Escapes: \r \n \t \xNN \\
//   node p15.mjs mark TEXT             write a note into the log, and start a new count from here
//   node p15.mjs count                 the `S xx p` / `J xx p` lines since the last mark, and their totals
//   node p15.mjs tail [N]              the last N lines received (default 20)
//
// Why hold the port: a cartridge that prints into a closed port can hang (found 2026-11-09), and the
// DIAG build prints on every step. So `serve` runs from the start of the session to the end, and everything else
// talks to it through files in queue/, as forge's bench/daemon.mjs does.
//
// The port is opened as AC6502-PICOVDP's tools/lib/ace.mjs opens it: non-blocking, set raw with stty, and read
// through Node's tty stream, with no serialport package (which reads nothing on this Mac).
//
// Files: logs/session-STAMP.raw (the bytes as received), logs/session-STAMP.log (one line per event: time, RX line,
// TX bytes, MARK text), logs/current (the name of the session in progress).
import { execFileSync } from 'node:child_process'
import { appendFileSync, constants, existsSync, mkdirSync, openSync, readFileSync, readdirSync, renameSync, unlinkSync,
  writeFileSync, writeSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { ReadStream } from 'node:tty'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const LOGS = join(HERE, 'logs')
const QUEUE = join(HERE, 'queue')
const BAUD = 19200
const STEP = /^([SJ]) ([0-9A-F]{2}) (\d)$/

mkdirSync(LOGS, { recursive: true })
mkdirSync(QUEUE, { recursive: true })

const stamp = () => new Date().toISOString()
const arg = (name, args) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined }

/** `A\r\n` and `\x2C` as bytes. */
function unescape(text) {
  const out = []
  for (let i = 0; i < text.length; i++) {
    if (text[i] !== '\\') { out.push(text.charCodeAt(i) & 0xff); continue }
    const c = text[++i]
    if (c === 'r') out.push(0x0d)
    else if (c === 'n') out.push(0x0a)
    else if (c === 't') out.push(0x09)
    else if (c === '\\') out.push(0x5c)
    else if (c === 'x') { out.push(parseInt(text.slice(i + 1, i + 3), 16)); i += 2 }
    else throw new Error(`unknown escape \\${c}`)
  }
  return Buffer.from(out)
}

function currentLog() {
  const name = existsSync(join(LOGS, 'current')) ? readFileSync(join(LOGS, 'current'), 'utf8').trim() : ''
  if (!name) { console.error('p15: no session: start one with `node p15.mjs serve`'); process.exit(1) }
  return join(LOGS, `${name}.log`)
}

/** Hand a command to the server: written whole, then renamed, so it never sees half a file. */
function enqueue(command) {
  const file = join(QUEUE, `${Date.now()}-${process.pid}.cmd`)
  writeFileSync(`${file}.tmp`, JSON.stringify(command))
  renameSync(`${file}.tmp`, file)
}

function findPort() {
  if (process.env.ACE_PORT) return process.env.ACE_PORT
  const ports = readdirSync('/dev').filter((n) => n.startsWith('cu.usbserial')).sort()
  return ports.length ? `/dev/${ports[0]}` : null
}

function serve(args) {
  const path = arg('--port', args) ?? findPort()
  if (!path) { console.error('p15: no /dev/cu.usbserial-* port: is the ACE\'s serial cable plugged in?'); process.exit(1) }
  const name = `session-${stamp().replace(/[:.]/g, '-')}`
  const raw = join(LOGS, `${name}.raw`)
  const log = join(LOGS, `${name}.log`)
  writeFileSync(join(LOGS, 'current'), name)
  writeFileSync(raw, '')
  appendFileSync(log, `${stamp()} OPEN ${path}\n`)

  const fd = openSync(path, constants.O_RDWR | constants.O_NOCTTY | constants.O_NONBLOCK)
  // A pty (for a dry run against the emulator) takes no baud rate; a real port does.
  try {
    execFileSync('stty', ['-f', path, String(BAUD), 'raw', '-echo', '-crtscts', 'clocal', 'cs8', '-cstopb', '-parenb'])
  } catch {
    execFileSync('stty', ['-f', path, 'raw', '-echo'])
  }
  let line = ''
  const stream = new ReadStream(fd)
  stream.on('data', (chunk) => {
    appendFileSync(raw, chunk)
    for (const byte of chunk) {
      if (byte === 0x0a) continue
      if (byte === 0x0d) {
        if (line) appendFileSync(log, `${stamp()} RX ${line}\n`)
        line = ''
      } else {
        line += byte >= 0x20 && byte < 0x7f ? String.fromCharCode(byte) : `\\x${byte.toString(16).padStart(2, '0')}`
      }
    }
  })
  stream.on('error', (e) => appendFileSync(log, `${stamp()} ERROR ${e.message}\n`))

  setInterval(() => {
    for (const file of readdirSync(QUEUE).filter((f) => f.endsWith('.cmd')).sort()) {
      const command = JSON.parse(readFileSync(join(QUEUE, file), 'utf8'))
      unlinkSync(join(QUEUE, file))
      if (command.kind === 'send') {
        const bytes = Buffer.from(command.bytes, 'hex')
        writeSync(fd, bytes)
        appendFileSync(log, `${stamp()} TX ${[...bytes].map((b) => b.toString(16).padStart(2, '0').toUpperCase()).join(' ')}\n`)
      } else if (command.kind === 'mark') {
        appendFileSync(log, `${stamp()} MARK ${command.text}\n`)
      }
    }
  }, 20)
  console.log(`p15: holding ${path}; logging to logs/${name}.log (Ctrl-C to end the session)`)
  process.on('SIGINT', () => { appendFileSync(log, `${stamp()} CLOSE\n`); process.exit(0) })
}

/** The log since the last MARK. */
function sinceMark() {
  const lines = readFileSync(currentLog(), 'utf8').split('\n').filter(Boolean)
  let from = 0
  lines.forEach((l, i) => { if (l.split(' ')[1] === 'MARK') from = i })
  return lines.slice(from)
}

function count() {
  const lines = sinceMark()
  if (lines[0]?.split(' ')[1] === 'MARK') console.log(`since: ${lines[0].split(' ').slice(2).join(' ')}`)
  const totals = { S: 0, J: 0 }
  for (const l of lines) {
    const [time, kind, ...rest] = l.split(' ')
    const text = rest.join(' ')
    if (kind === 'TX') console.log(`${time.slice(11, 23)}  sent  ${text}`)
    // A step line can arrive joined to control bytes left in the line buffer (the CartReads loader's XMODEM NAKs,
    // logged as `\x15`), so those are dropped from the front before matching.
    const m = kind === 'RX' && STEP.exec(text.replace(/^(\\x[0-9a-fA-F]{2})+/, ''))
    if (m) { totals[m[1]]++; console.log(`${time.slice(11, 23)}  ${m[1] === 'S' ? 'serial' : 'stick '} $${m[2]} -> picture ${m[3]}`) }
  }
  console.log(`steps: ${totals.S} serial, ${totals.J} stick`)
}

const [command, ...rest] = process.argv.slice(2)
if (command === 'serve') serve(rest)
else if (command === 'send') { const bytes = unescape(rest.join(' ')); currentLog(); enqueue({ kind: 'send', bytes: bytes.toString('hex') }); console.log(`queued ${bytes.length} byte(s)`) }
else if (command === 'mark') { currentLog(); enqueue({ kind: 'mark', text: rest.join(' ') }); console.log('marked') }
else if (command === 'count') count()
else if (command === 'tail') {
  const n = Number(rest[0] ?? 20)
  console.log(readFileSync(currentLog(), 'utf8').split('\n').filter((l) => l.split(' ')[1] === 'RX').slice(-n).join('\n'))
} else {
  console.error('usage: node p15.mjs serve [--port PATH] | send BYTES | mark TEXT | count | tail [N]')
  process.exit(2)
}
