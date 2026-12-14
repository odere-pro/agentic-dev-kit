import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile, writeFile, mkdtemp, mkdir } from 'node:fs/promises'
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import {
  printCommand, parsePrint, diffPrints, externalCode, needsReplan, sourcesMoved,
  isLargeReplan, planHeader, planEntry, writeCommand, printLines, sourcePaths, tasksRunner,
} from './drift.mjs'

const KINDS = { requirements: ['plan/TASKS.md', 'docs/product.md'], design: ['plan/PROFILE.md', 'docs/design.md'] }
const IGNORE = ['plan/.team-run/', 'plan/PLAN-CHANGES.md']
const print = (over = {}) => ({
  head: 'a'.repeat(40),
  dirty: {},
  files: { 'plan/TASKS.md': '1', 'docs/product.md': '2', 'plan/PROFILE.md': '3', 'docs/design.md': '4' },
  committed: [],
  ...over,
})

const RUNNER = tasksRunner(new URL('..', import.meta.url).pathname)
const sh = (cwd, cmd) => execFileSync('sh', ['-c', cmd], { cwd, encoding: 'utf8' })
const git = (cwd, ...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=tester', '-c', 'commit.gpgsign=false', ...a], { cwd, encoding: 'utf8' })

async function repo() {
  const dir = await mkdtemp(join(tmpdir(), 'drift-'))
  git(dir, 'init', '-q', '-b', 'main')
  await mkdir(join(dir, 'plan'))
  await writeFile(join(dir, 'plan/TASKS.md'), '# Tasks\n')
  await writeFile(join(dir, 'app.py'), 'x = 1\n')
  git(dir, 'add', '.')
  git(dir, 'commit', '-q', '-m', 'init')
  return dir
}

test('TB-23 a change of the task file or a product source counts as requirements', () => {
  const ch = diffPrints(print(), print({ files: { ...print().files, 'plan/TASKS.md': '9', 'docs/product.md': '8' } }), KINDS, IGNORE)
  assert.deepEqual(ch.requirements, ['docs/product.md', 'plan/TASKS.md'])
  assert.deepEqual(ch.design, [])
  assert.deepEqual(ch.code, [])
})

test('TB-23 a change of the profile or a design source counts as design', () => {
  const ch = diffPrints(print(), print({ files: { ...print().files, 'plan/PROFILE.md': '9', 'docs/design.md': 'gone' } }), KINDS, IGNORE)
  assert.deepEqual(ch.design, ['docs/design.md', 'plan/PROFILE.md'])
  assert.deepEqual(ch.requirements, [])
})

test('TB-23 an edited dirty file and a commit count as code, state files do not', () => {
  const before = print({ dirty: { 'src/a.py': 'h1', 'plan/PLAN-CHANGES.md': 'p1' } })
  const after = print({
    head: 'b'.repeat(40),
    dirty: { 'src/a.py': 'h2', 'plan/PLAN-CHANGES.md': 'p2', 'plan/.team-run/plan-state.txt': 's' },
    committed: ['src/b.py', 'plan/TASKS.md'],
  })
  const ch = diffPrints(before, after, KINDS, IGNORE)
  assert.deepEqual(ch.code, ['src/a.py', 'src/b.py'])
  assert.equal(ch.headMoved, true)
})

test('TB-23 the same print or a missing print gives no change', () => {
  assert.equal(needsReplan(diffPrints(print(), print(), KINDS, IGNORE)), false)
  assert.equal(needsReplan(diffPrints(null, print(), KINDS, IGNORE)), false)
  assert.equal(needsReplan(diffPrints(print(), null, KINDS, IGNORE)), false)
})

test('TB-23 parsePrint reads the current lines and the saved state apart', () => {
  const p = parsePrint([
    'SAVED VERSION 3', 'SAVED PENDING after a replan', 'SAVED HEAD ' + 'c'.repeat(40), 'SAVED FILE 1 plan/TASKS.md',
    'HEAD ' + 'd'.repeat(40), 'DIRTY h1 src/a b.py', 'FILE 2 plan/TASKS.md', 'COMMITTED src/c.py',
  ].join('\n'))
  assert.equal(p.head, 'd'.repeat(40))
  assert.deepEqual(p.dirty, { 'src/a b.py': 'h1' })
  assert.deepEqual(p.files, { 'plan/TASKS.md': '2' })
  assert.deepEqual(p.committed, ['src/c.py'])
  assert.equal(p.saved.version, 3)
  assert.equal(p.saved.pending, 'after a replan')
  assert.deepEqual(p.saved.print.files, { 'plan/TASKS.md': '1' })
})

test('TB-23 parsePrint gives null for empty or prose output', () => {
  for (const text of [undefined, '', 'The command ran fine.']) assert.equal(parsePrint(text), null)
})

test('TB-23 sourcePaths keeps only clean relative paths', () => {
  assert.deepEqual(sourcePaths(['./docs/a.md', ' docs/b.md ', '', 7, 'x\ny', null]), ['docs/a.md', 'docs/b.md'])
  assert.deepEqual(sourcePaths(undefined), [])
})

test('TB-23 the print command finds a commit, an edit and a task file change in a real repo', async () => {
  const dir = await repo()
  const files = ['plan/TASKS.md', 'docs/none.md']
  const state = 'plan/.team-run/plan-state.txt'
  const first = parsePrint(sh(dir, printCommand({ runner: RUNNER, files, state, version: 1, save: true })))
  assert.equal(first.saved, null)
  assert.equal(first.files['docs/none.md'], 'gone')
  await writeFile(join(dir, 'app.py'), 'x = 2\n')
  git(dir, 'commit', '-q', '-am', 'edit')
  await writeFile(join(dir, 'plan/TASKS.md'), '# Tasks\n- new\n')
  await writeFile(join(dir, "it's.py"), 'y = 1\n')
  const second = parsePrint(sh(dir, printCommand({ runner: RUNNER, files, state, base: first.head })))
  assert.equal(second.saved.version, 1)
  const ch = diffPrints(second.saved.print, second, { requirements: files, design: [] }, ['plan/.team-run/'])
  assert.deepEqual(ch.requirements, ['plan/TASKS.md'])
  assert.deepEqual(ch.code, ['app.py', "it's.py"])
})

test('TB-23 the print command quotes a hostile path and runs nothing from it', async () => {
  const dir = await repo()
  const out = sh(dir, printCommand({ runner: RUNNER, files: ["a'; touch pwned; '"], state: '' }))
  assert.match(out, /^FILE gone /m)
  assert.throws(() => execFileSync('test', ['-e', join(dir, 'pwned')]))
})

test('TB-23 sourcesMoved compares only the source files', () => {
  const only = { head: '', dirty: {}, files: { ...print().files }, committed: [] }
  assert.equal(sourcesMoved(print({ dirty: { 'x.py': '1' } }), only), false)
  assert.equal(sourcesMoved(print(), { ...only, files: { ...only.files, 'plan/TASKS.md': '7' } }), true)
  assert.equal(sourcesMoved(null, only), false)
})

test('TB-24 files that the team wrote do not cause a replan', () => {
  const ch = { requirements: [], design: [], code: ['src/a.py', 'src/b.py'], headMoved: false }
  assert.deepEqual(externalCode(ch, ['./src/a.py']).code, ['src/b.py'])
  assert.equal(needsReplan(externalCode(ch, ['src/a.py', 'src/b.py'])), false)
  assert.deepEqual(ch.code, ['src/a.py', 'src/b.py'])
})

test('TB-25 a cut, a red line or a changed done task makes a large replan', () => {
  assert.equal(isLargeReplan([{ item: 'T-4', action: 'cut' }], []), true)
  assert.equal(isLargeReplan([{ item: 'T-4', action: 'keep', red_line: true }], []), true)
  assert.equal(isLargeReplan([{ item: 'T-1: login', action: 'split' }], ['T-1']), true)
})

test('TB-25 a respec of an open task is a small replan', () => {
  assert.equal(isLargeReplan([{ item: 'T-12', action: 'split' }], ['T-1']), false)
  assert.equal(isLargeReplan([{ item: 'T-1', action: 'keep' }, { item: 'T-5', action: 'add' }], ['T-1']), false)
  assert.equal(isLargeReplan(undefined, undefined), false)
})

test('TB-28 planHeader names the version and points to the change file', () => {
  assert.equal(planHeader(0, null, 'P.md'), '')
  assert.equal(planHeader(1, null, 'P.md'), 'Plan version 1.')
  const h = planHeader(2, { requirements: ['a'], design: [], code: ['b', 'c'] }, 'plan/PLAN-CHANGES.md')
  assert.match(h, /Plan version 2/)
  assert.match(h, /requirements 1, design 0, code 2/)
  assert.match(h, /plan\/PLAN-CHANGES\.md/)
})

test('TB-27 planEntry lists the why, the paths and the decisions', () => {
  const code = Array.from({ length: 25 }, (_, i) => `src/f${i}.py`)
  const text = planEntry(2, 'since the last run', { requirements: ['plan/TASKS.md'], design: [], code }, [{ item: 'T-1', action: 'split', reason: 'new AC' }]).join('\n')
  assert.match(text, /^## Plan version 2$/m)
  assert.match(text, /since the last run/)
  assert.match(text, /Design: none/)
  assert.match(text, /and 5 more/)
  assert.match(text, /T-1: split \(new AC\)/)
})

test('TB-27 writeCommand appends lines and printLines round-trips a print', async () => {
  const dir = await repo()
  const p = print({ dirty: { 'src/a.py': 'h' } })
  sh(dir, writeCommand(RUNNER, 'plan/.team-run/plan-state.txt', printLines(p, 4, 'after a replan'), false))
  sh(dir, writeCommand(RUNNER, 'plan/PLAN-CHANGES.md', ['## Plan version 4', "it's ok"], true))
  sh(dir, writeCommand(RUNNER, 'plan/PLAN-CHANGES.md', ['## Plan version 5'], true))
  const back = parsePrint(sh(dir, printCommand({ runner: RUNNER, files: [], state: 'plan/.team-run/plan-state.txt' })))
  assert.equal(back.saved.version, 4)
  assert.equal(back.saved.pending, 'after a replan')
  assert.deepEqual(back.saved.print.dirty, p.dirty)
  const log = await readFile(join(dir, 'plan/PLAN-CHANGES.md'), 'utf8')
  assert.equal(log, "## Plan version 4\nit's ok\n## Plan version 5\n")
})

test('TB-26 team-build.js holds the same drift code as drift.mjs, with no import', async () => {
  const here = new URL('.', import.meta.url)
  const drift = (await readFile(new URL('drift.mjs', here), 'utf8')).replaceAll('export ', '').trim()
  const team = await readFile(new URL('team-build.js', here), 'utf8')
  assert.ok(team.includes(drift))
  assert.ok(!/^import /m.test(team))
})
