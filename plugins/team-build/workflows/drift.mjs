const HEX = /^[0-9a-f]{7,64}$/
const shq = s => `'${String(s).replace(/'/g, `'\\''`)}'`
const norm = p => String(p).trim().replace(/^\.\//, '')
const blankPrint = () => ({ head: '', dirty: {}, files: {}, committed: [] })
const MAX_LISTED = 20

export function sourcePaths(list) {
  const ok = p => typeof p === 'string' && p.trim() !== '' && !/[\r\n]/.test(p)
  return (Array.isArray(list) ? list : []).filter(ok).map(norm).slice(0, 50)
}

export function printCommand({ files = [], state = '', base = '', version = 0, pending = '', save = false }) {
  const hash = tag => `if [ -f "$f" ]; then printf '${tag} %s %s\\n' "$(git hash-object -- "$f")" "$f"; else printf '${tag} gone %s\\n' "$f"; fi`
  const body = [
    `h=$(git rev-parse HEAD 2>/dev/null || echo none); printf 'HEAD %s\\n' "$h"`,
    `git status --porcelain=v1 -z -uall 2>/dev/null | tr '\\0' '\\n' | cut -c4- | while IFS= read -r f; do ${hash('DIRTY')}; done`,
    ...(HEX.test(base) ? [`if [ "$h" != ${shq(base)} ]; then git diff --name-only -z ${shq(base)} HEAD 2>/dev/null | tr '\\0' '\\n' | sed 's/^/COMMITTED /'; fi`] : []),
    ...(files.length ? [`for f in ${files.map(shq).join(' ')}; do ${hash('FILE')}; done`] : []),
  ].join('; ')
  const read = state ? [`if [ -f ${shq(state)} ]; then sed 's/^/SAVED /' ${shq(state)}; fi`] : []
  if (!save || !state) return [...read, body].join('; ')
  const head = [`printf 'VERSION %s\\n' ${Number(version) || 0}`, ...(pending ? [`printf 'PENDING %s\\n' ${shq(pending)}`] : [])]
  return [...read, `out=$(${body})`, `printf '%s\\n' "$out"`, `mkdir -p "$(dirname ${shq(state)})"`, `{ ${head.join('; ')}; printf '%s\\n' "$out"; } > ${shq(state)}`].join('; ')
}

function readLine(line, into) {
  const [tag, ...rest] = line.split(' ')
  if (tag === 'HEAD') return { ...into, head: rest[0] || '' }
  if (tag === 'DIRTY' && rest.length > 1) return { ...into, dirty: { ...into.dirty, [rest.slice(1).join(' ')]: rest[0] } }
  if (tag === 'FILE' && rest.length > 1) return { ...into, files: { ...into.files, [rest.slice(1).join(' ')]: rest[0] } }
  if (tag === 'COMMITTED' && rest.length) return { ...into, committed: [...into.committed, rest.join(' ')] }
  return into
}

export function parsePrint(text) {
  let cur = blankPrint()
  let saved = { version: 0, pending: '', print: blankPrint(), seen: false }
  for (const raw of String(text || '').split('\n')) {
    const line = raw.trimEnd()
    if (!line.startsWith('SAVED ')) { cur = readLine(line, cur); continue }
    const [tag, ...rest] = line.slice(6).split(' ')
    if (tag === 'VERSION') saved = { ...saved, seen: true, version: Number(rest[0]) || 0 }
    else if (tag === 'PENDING') saved = { ...saved, pending: rest.join(' ') }
    else saved = { ...saved, seen: true, print: readLine(line.slice(6), saved.print) }
  }
  if (!cur.head && !Object.keys(cur.files).length) return null
  return { ...cur, saved: saved.seen ? { version: saved.version, pending: saved.pending, print: saved.print } : null }
}

const changedKeys = (a, b) => [...new Set([...Object.keys(a || {}), ...Object.keys(b || {})])].filter(k => (a || {})[k] !== (b || {})[k]).sort()

export function diffPrints(before, after, kinds, ignore = []) {
  if (!before || !after) return { requirements: [], design: [], code: [], headMoved: false }
  const design = new Set((kinds.design || []).map(norm))
  const sources = new Set([...(kinds.requirements || []).map(norm), ...design])
  const skip = p => sources.has(p) || ignore.some(i => (i.endsWith('/') ? p.startsWith(i) : p === i))
  const files = changedKeys(before.files, after.files)
  const headMoved = !!before.head && !!after.head && before.head !== after.head
  const moved = [...changedKeys(before.dirty, after.dirty), ...(headMoved ? after.committed || [] : [])]
  return {
    requirements: files.filter(p => !design.has(p)),
    design: files.filter(p => design.has(p)),
    code: [...new Set(moved.map(norm))].filter(p => !skip(p)).sort(),
    headMoved,
  }
}

export function sourcesMoved(before, after) {
  if (!before || !after) return false
  return changedKeys(before.files, after.files).length > 0
}

export function externalCode(changes, ownFiles) {
  const own = new Set((ownFiles || []).map(norm))
  return { ...changes, code: changes.code.filter(p => !own.has(p)) }
}

export function needsReplan(changes) {
  return changes.requirements.length + changes.design.length + changes.code.length > 0
}

export function isLargeReplan(decisions, doneIds) {
  const done = (doneIds || []).map(String)
  const isDone = item => done.some(id => item === id || (item.startsWith(id) && !/[A-Za-z0-9-]/.test(item.charAt(id.length))))
  return (decisions || []).some(d => d.action === 'cut' || d.red_line === true || (d.action !== 'keep' && isDone(String(d.item || ''))))
}

export function planHeader(version, changes, changeFile) {
  if (!version) return ''
  if (!changes) return `Plan version ${version}.`
  const n = k => (changes[k] || []).length
  return `Plan version ${version}. The plan changed (requirements ${n('requirements')}, design ${n('design')}, code ${n('code')} paths). Read version ${version} in ${changeFile} before you act. Keep work that fits the new acceptance criteria. Remove work that conflicts with them.`
}

export function planEntry(version, why, changes, decisions) {
  const list = xs => (xs.length ? xs.slice(0, MAX_LISTED).join(', ') + (xs.length > MAX_LISTED ? `, and ${xs.length - MAX_LISTED} more` : '') : 'none')
  return [
    `## Plan version ${version}`, '',
    `- Why: ${why}`,
    `- Requirements: ${list(changes.requirements)}`,
    `- Design: ${list(changes.design)}`,
    `- Code: ${list(changes.code)}`,
    '- Decisions:',
    ...(decisions || []).map(d => `  - ${d.item}: ${d.action} (${d.reason || 'no reason'})`), '',
  ]
}

export function printLines(print, version, pending) {
  return [
    `VERSION ${Number(version) || 0}`,
    ...(pending ? [`PENDING ${pending}`] : []),
    `HEAD ${print.head}`,
    ...Object.entries(print.dirty).map(([p, h]) => `DIRTY ${h} ${p}`),
    ...Object.entries(print.files).map(([p, h]) => `FILE ${h} ${p}`),
  ]
}

export function writeCommand(path, lines, append) {
  return `mkdir -p "$(dirname ${shq(path)})"; printf '%s\\n' ${lines.map(shq).join(' ')} ${append ? '>>' : '>'} ${shq(path)}`
}
