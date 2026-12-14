import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'

const SOURCE = await readFile(new URL('team-build.js', import.meta.url), 'utf8')
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const BODY = SOURCE.replace(/^export const meta/m, 'const meta')

const PROFILE = { audience: 'the reader', log_command: 'make log', handover: false }

function fakes(script = {}) {
  const calls = []
  const logs = []
  const agent = async (prompt, opts) => {
    calls.push({ prompt, opts })
    const key = opts.label.split(':')[0].replace(/ #\d+$/, '')
    const make = script[key] || script[opts.agentType]
    if (!make) return { handover: false }
    return typeof make === 'function' ? make(prompt, opts, calls) : make
  }
  const parallel = async fns => Promise.all(fns.map(fn => fn()))
  return { calls, logs, agent, parallel, phase: () => {}, log: m => logs.push(m) }
}

async function runScript(args, script) {
  const f = fakes(script)
  const fn = new AsyncFunction('args', 'agent', 'parallel', 'phase', 'log', BODY)
  const result = await fn(args, f.agent, f.parallel, f.phase, f.log)
  return { result, ...f }
}

const OPEN = { finished: false, next: [], open_count: 1, handover: false, blocked_on_owner: 'owner step' }
const DONE = { finished: true, next: [], open_count: 0, handover: false }

test('TB-14 missing tasks arg ends with error before any agent call', async () => {
  const r = await runScript({ profile: 'plan/PROFILE.md' }, {})
  assert.equal(r.result.status, 'error')
  assert.equal(r.calls.length, 0)
})

test('TB-14 missing profile arg ends with error before any agent call', async () => {
  const r = await runScript({ tasks: 'TASKS.md' }, {})
  assert.equal(r.result.status, 'error')
  assert.equal(r.calls.length, 0)
})

test('TB-14 no args at all ends with error and names both args', async () => {
  const r = await runScript(undefined, {})
  assert.equal(r.result.status, 'error')
  assert.match(r.result.message, /tasks/)
  assert.match(r.result.message, /profile/)
  assert.equal(r.calls.length, 0)
})

test('TB-14 source holds no default app', () => {
  assert.ok(!/A\.app\b/.test(SOURCE))
  assert.ok(!/spec\//.test(SOURCE))
})

test('TB-15 calls plugin-qualified agent types', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals: [] },
    { orchestrator: PROFILE },
  )
  const types = new Set(r.calls.map(c => c.opts.agentType))
  assert.ok([...types].every(t => t.includes(':')), [...types].join())
  assert.ok(types.has('team-build:product-manager'))
})

test('TB-15 source names the shared agents', () => {
  for (const name of ['reg-check:compliance-officer', 'house-rules:reviewer', 'house-rules:tester', "'privacy-officer'"]) {
    assert.ok(SOURCE.includes(name), name)
  }
})

test('TB-15 audience comes from the profile read, not from the script', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals: [] },
    { orchestrator: { ...PROFILE, audience: 'night-shift nurses' } },
  )
  const pm = r.calls.find(c => c.opts.agentType === 'team-build:product-manager')
  assert.ok(pm.prompt.includes('night-shift nurses'))
  assert.ok(pm.prompt.includes('P.md'))
})

test('TB-16 run waits after the plan without approval', async () => {
  const r = await runScript({ tasks: 'T.md', profile: 'P.md' }, { orchestrator: PROFILE })
  assert.equal(r.result.status, 'waiting for owner: after the plan')
})

test('TB-16 a named person passes the plan stop and the run waits before the close', async () => {
  const approvals = [{ stop: 'after the plan', person: 'owner' }]
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals },
    { orchestrator: (p) => (/Update/.test(p) ? DONE : PROFILE) },
  )
  assert.equal(r.result.status, 'waiting for owner: before the close')
})

test('TB-17 a passed stop runs the profile log command', async () => {
  const approvals = [{ stop: 'after the plan', person: 'owner' }]
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals },
    { orchestrator: (p) => (/Update/.test(p) ? DONE : PROFILE) },
  )
  const logCall = r.calls.find(c => c.prompt.includes(" run-log --profile 'P.md'"))
  assert.ok(logCall)
  assert.ok(logCall.prompt.includes("'owner approval: after the plan (owner)'"))
})

test('TB-17 an empty log command skips the log step', async () => {
  const approvals = [{ stop: 'after the plan', person: 'owner' }]
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals },
    { orchestrator: (p) => (/Update/.test(p) ? DONE : { ...PROFILE, log_command: '  ' }) },
  )
  assert.ok(!r.calls.some(c => c.opts.label.includes(':log')))
})

test('TB-16 owner-blocked run reports it', async () => {
  const approvals = ['after the plan', 'before the close'].map(stop => ({ stop, person: 'owner' }))
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals },
    { orchestrator: (p) => (/Update/.test(p) ? OPEN : PROFILE) },
  )
  assert.match(r.result.status, /blocked on owner/)
})

const H = 'a'.repeat(40)
const printText = (tasks, saved) => [
  ...(saved ? ['SAVED VERSION 1', `SAVED HEAD ${H}`, `SAVED FILE ${saved} T.md`, 'SAVED FILE 3 P.md'] : []),
  `HEAD ${H}`, `FILE ${tasks} T.md`, 'FILE 3 P.md',
].join('\n')
const TASK = { id: 'T-1', lane: 'code', phase: 'P1', title: 'one', spec: 's', ac: ['a'] }
const PASSED = ['after the plan', 'before the close'].map(stop => ({ stop, person: 'owner' }))

function orch({ print, picks = [DONE] }) {
  let pick = 0
  return (p, opts) => {
    if (opts.label === 'orchestrator:profile') return PROFILE
    if (opts.label.startsWith('orchestrator:print')) return { stdout: print(opts.label), handover: false }
    if (/and pick the next tasks/.test(p)) return picks[Math.min(pick++, picks.length - 1)]
    return { done: true, stdout: '', handover: false }
  }
}
const labels = r => r.calls.map(c => c.opts.label)
const firstIndex = (r, re) => labels(r).findIndex(l => re.test(l))

test('TB-27 a resumed run with a changed task file replans before the first pick', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('2', '1') }), pm: { decisions: [{ item: 'T-1', action: 'split', reason: 'new AC' }], handover: false } },
  )
  const replan = firstIndex(r, /^pm:replan/)
  const pick = r.calls.findIndex(c => /and pick the next tasks/.test(c.prompt))
  assert.ok(replan >= 0 && replan < pick, labels(r).join())
  assert.ok(!labels(r).includes('pm:validate'))
  const write = r.calls.find(c => c.prompt.includes('PLAN-CHANGES.md') && c.prompt.includes('## Plan version 2'))
  assert.ok(write)
  assert.match(write.prompt, /since the last run/)
  assert.match(r.calls[pick].prompt, /Plan version 2/)
  assert.equal(r.result.stats.replans, 1)
  assert.equal(r.result.status, 'finished')
})

test('TB-27 a resumed run with no change does not replan', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1') }) },
  )
  assert.equal(firstIndex(r, /^pm:replan/), -1)
  assert.equal(r.result.stats.replans, 0)
})

test('TB-28 a change during a round pauses the next pick until the replan is done', async () => {
  let built = false
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText(built ? '5' : '1', '1'), picks: [{ ...DONE, finished: false, open_count: 1, next: [TASK] }, DONE] }),
      developer: { done: true, summary: 's', files: ['src/a.py'], follow_ups: [], handover: false },
      qa: () => { built = true; return { pass: true, failures: [], handover: false } },
      pm: { decisions: [], handover: false },
    },
  )
  const picks = r.calls.map((c, i) => (/and pick the next tasks/.test(c.prompt) ? i : -1)).filter(i => i >= 0)
  const replan = firstIndex(r, /^pm:replan/)
  assert.equal(picks.length, 2)
  assert.ok(picks[0] < replan && replan < picks[1], labels(r).join())
  assert.match(r.calls[picks[1]].prompt, /Plan version 2/)
  assert.match(r.calls.find(c => c.prompt.includes('## Plan version 2')).prompt, /during the run/)
})

test('TB-28 a source change before a fix round marks the task stale, not blocked', async () => {
  let failed = false
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: l => printText(failed && l.endsWith('T-1') ? '9' : '1', '1'), picks: [{ ...DONE, finished: false, open_count: 1, next: [TASK] }, DONE] }),
      developer: { done: true, summary: 's', files: [], follow_ups: [], handover: false },
      qa: () => { failed = true; return { pass: false, failures: [{ ac: 'a', fix: 'f' }], handover: false } },
    },
  )
  assert.equal(r.calls.filter(c => c.opts.label.startsWith('developer')).length, 1)
  assert.equal(r.result.stats.blocked, 0)
  assert.equal(r.result.stats.stale, 1)
  const pick2 = r.calls.filter(c => /and pick the next tasks/.test(c.prompt))[1]
  assert.match(pick2.prompt, /"stale":true/)
})

test('TB-29 a large replan waits for the owner', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('2', '1') }), pm: { decisions: [{ item: 'T-1', action: 'cut', reason: 'gone' }], handover: false } },
  )
  assert.equal(r.result.status, 'waiting for owner: after a replan')
  assert.ok(!r.calls.some(c => /and pick the next tasks/.test(c.prompt)))
  const save = r.calls.find(c => c.prompt.includes('PENDING after a replan'))
  assert.ok(save)
})

test('TB-29 a named person passes the replan stop once and the log runs', async () => {
  const approvals = [...PASSED, { stop: 'after a replan', person: 'owner' }]
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals },
    { orchestrator: orch({ print: () => printText('2', '1') }), pm: { decisions: [{ item: 'T-1', action: 'cut', reason: 'gone' }], handover: false } },
  )
  assert.equal(r.result.status, 'finished')
  assert.ok(r.calls.some(c => c.prompt.includes(' run-log ') && c.prompt.includes('after a replan')))
})

const PICK = { ...DONE, finished: false, open_count: 1, next: [TASK] }
const FAIL = { pass: false, failures: [{ ac: 'a', fix: 'f' }], handover: false }
const BUILT = { done: true, summary: 's', files: [], follow_ups: [], handover: false }
const picksOf = r => r.calls.filter(c => /and pick the next tasks/.test(c.prompt))
const blockedWrite = r => r.calls.find(c => c.opts.label === 'orchestrator:write' && c.prompt.includes('BLOCKED.md'))

test('TB-32 a task blocked after 2 send-backs goes to BLOCKED.md and is never built again', async () => {
  const r = await runScript(
    { tasks: 'plan/T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [PICK, PICK, DONE] }), developer: BUILT, qa: FAIL, pm: { decisions: [], handover: false } },
  )
  assert.equal(r.calls.filter(c => c.opts.label.startsWith('developer')).length, 3)
  assert.equal(r.result.stats.blocked, 1)
  const write = blockedWrite(r)
  assert.ok(write, labels(r).join())
  assert.match(write.prompt, /plan\/BLOCKED\.md/)
  assert.match(write.prompt, /T-1/)
  const second = picksOf(r)[1]
  assert.match(second.prompt, /Blocked ids[^\n]*"T-1"/)
  assert.match(second.prompt, /waits on a blocked task/)
  assert.ok(r.logs.some(l => /T-1/.test(l) && /blocked/.test(l)))
})

test('TB-32 a split of the blocked task reaches the PM with the BLOCKED.md hint', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [PICK, DONE] }), developer: BUILT, qa: FAIL, pm: { decisions: [], handover: false } },
  )
  const triage = r.calls.find(c => c.opts.label === 'pm:triage')
  assert.ok(triage)
  assert.match(triage.prompt, /Blocked after 3 failed QA checks: task T-1/)
  assert.match(triage.prompt, /BLOCKED\.md/)
})

test('TB-33 a builder with no result blocks the task instead of dropping it', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [PICK, DONE] }), developer: () => null, pm: { decisions: [], handover: false } },
  )
  assert.equal(r.result.stats.blocked, 1)
  assert.ok(blockedWrite(r))
  assert.match(r.calls.find(c => c.opts.label === 'pm:triage').prompt, /task T-1/)
  assert.match(picksOf(r)[1].prompt, /"blocked":\[/)
})

test('TB-33 a QA check with no result blocks the task', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [PICK, DONE] }), developer: BUILT, qa: () => null, pm: { decisions: [], handover: false } },
  )
  assert.equal(r.result.stats.blocked, 1)
  assert.ok(blockedWrite(r))
})

const QTASK = { ...TASK, id: 'Q-1', lane: 'qa', title: 'check' }
const QPICK = { ...DONE, finished: false, open_count: 1, next: [QTASK] }

test('TB-34 a qa-lane task is blocked after its third failed check and never checked again', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [QPICK, QPICK, QPICK, QPICK, DONE] }), qa: FAIL, pm: { decisions: [], handover: false } },
  )
  assert.equal(r.calls.filter(c => c.opts.label.startsWith('qa:Q-1')).length, 3)
  assert.equal(r.result.stats.blocked, 1)
  assert.match(blockedWrite(r).prompt, /Q-1 check: blocked after 3 failed QA checks/)
  assert.ok(r.logs.some(l => /dropped 1 picks of blocked tasks/.test(l)))
})

test('TB-34 one failed check of a qa-lane task gives follow-ups and does not block it', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [QPICK, DONE] }), qa: FAIL, pm: { decisions: [], handover: false } },
  )
  assert.equal(r.result.stats.blocked, 0)
  assert.equal(blockedWrite(r), undefined)
  assert.match(r.calls.find(c => c.opts.label === 'pm:triage').prompt, /Fix: a/)
  assert.match(picksOf(r)[1].prompt, /qa task whose check failed waits on its fix tasks/)
})

const itemsIn = p => JSON.parse(p.slice(p.indexOf('Items: ') + 7))
const addAll = (p, opts) => (opts.label === 'pm:triage'
  ? { decisions: itemsIn(p).map(x => ({ item: x.title, action: 'add', reason: 'r', lane: 'code', ac: x.ac })), handover: false }
  : { decisions: [], ok: true, issues: [], follow_ups: [], handover: false })
const EM_OK = { agree: true, objections: [], ok: true, issues: [], follow_ups: [], handover: false }
const followUp = title => ({ title, lane: 'code', reason: 'r', ac: ['the parser rejects bad input'] })
const builtWith = titles => { let i = 0; return () => ({ ...BUILT, follow_ups: [followUp(titles[Math.min(i++, titles.length - 1)])] }) }
const PASS = { pass: true, failures: [], handover: false }
const pickOf = (id, closed = []) => ({ finished: false, open_count: 1, handover: false, closed_phases: closed, next: [{ ...TASK, id }] })
const triageItems = r => r.calls.filter(c => c.opts.label === 'pm:triage').flatMap(c => itemsIn(c.prompt).map(x => x.title))

test('TB-35 a reworded copy of a decided follow-up is dropped before triage', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText('1', '1'), picks: [pickOf('T-1'), pickOf('T-2'), DONE] }),
      developer: builtWith(['Add an input check to the total parser', 'Add input checks to total parser']),
      qa: PASS, pm: addAll, em: EM_OK,
    },
  )
  assert.deepEqual(triageItems(r), ['Add an input check to the total parser'])
  assert.ok(r.logs.some(l => /dropped 1 repeated follow-ups/.test(l)), r.logs.join('\n'))
})

test('TB-35 two different follow-ups both reach triage', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText('1', '1'), picks: [pickOf('T-1'), pickOf('T-2'), DONE] }),
      developer: builtWith(['Add an input check to the total parser', 'Write the export guide page']),
      qa: PASS, pm: addAll, em: EM_OK,
    },
  )
  assert.equal(triageItems(r).length, 2)
})

test('TB-35 reworded copies in one batch reach triage once', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText('1', '1'), picks: [{ ...pickOf('T-1'), next: [TASK, { ...TASK, id: 'T-2', lane: 'docs' }] }, DONE] }),
      developer: builtWith(['Add an input check to the total parser']),
      'document-author': builtWith(['Add input checks to total parser']),
      qa: PASS, pm: addAll, em: EM_OK,
    },
  )
  assert.equal(triageItems(r).length, 1)
})

test('TB-35 blocked follow-ups of two tasks both reach triage', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText('1', '1'), picks: [pickOf('T-1'), pickOf('T-2'), DONE] }),
      developer: BUILT, qa: FAIL, pm: addAll, em: EM_OK,
    },
  )
  const titles = triageItems(r)
  assert.ok(titles.some(t => /task T-1/.test(t)) && titles.some(t => /task T-2/.test(t)), titles.join())
})

test('TB-36 a phase is reviewed at most twice', async () => {
  let n = 0
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText('1', '1'), picks: [pickOf('T-1'), pickOf('T-2', ['P1']), pickOf('T-3', ['P1']), pickOf('T-4', ['P1']), DONE] }),
      developer: BUILT, qa: PASS, pm: addAll, em: EM_OK,
      reviewer: () => ({ ok: false, issues: [], follow_ups: [followUp(`Fix defect number ${++n} of ${'abcdefgh'[n]} kind`)], handover: false }),
      compliance: EM_OK, privacy: EM_OK,
    },
  )
  assert.equal(r.calls.filter(c => c.opts.label === 'reviewer:review').length, 2)
  assert.ok(r.logs.some(l => /P1/.test(l) && /reviewed 2 times/.test(l)), r.logs.join('\n'))
})

function outsideEdits({ quietAfter = Infinity } = {}) {
  let edits = 0
  const print = () => [`HEAD ${H}`, 'FILE 1 T.md', 'FILE 3 P.md', ...(edits ? [`DIRTY ${edits} src/outside.py`] : [])].join('\n')
  const build = () => { if (edits < quietAfter) edits++; return BUILT }
  return { print, build }
}
const manyPicks = n => [...Array.from({ length: n }, (_, i) => pickOf(`T-${i + 1}`)), DONE]
const KEEP = { decisions: [], agree: true, objections: [], handover: false }

test('TB-37 with no replan limit, outside edits replan every round as before', async () => {
  const e = outsideEdits()
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: e.print, picks: manyPicks(5) }), developer: e.build, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(r.result.status, 'finished')
  assert.equal(r.result.stats.replans, 5)
})

test('TB-37 maxReplans stops the run for the owner when one more replan is needed', async () => {
  const e = outsideEdits()
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED, maxReplans: 2 },
    { orchestrator: orch({ print: e.print, picks: manyPicks(5) }), developer: e.build, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(r.result.status, 'waiting for owner: replan limit 2')
  assert.equal(r.result.stats.replans, 2)
})

test('TB-37 replanStreak stops only on back-to-back replans', async () => {
  const busy = outsideEdits()
  const r1 = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED, replanStreak: 2 },
    { orchestrator: orch({ print: busy.print, picks: manyPicks(5) }), developer: busy.build, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(r1.result.status, 'waiting for owner: code keeps changing')
  assert.equal(r1.result.stats.replans, 2)
  const once = outsideEdits({ quietAfter: 1 })
  const r2 = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED, replanStreak: 2 },
    { orchestrator: orch({ print: once.print, picks: manyPicks(5) }), developer: once.build, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(r2.result.status, 'finished')
  assert.equal(r2.result.stats.replans, 1)
})

const WEIGHTS = { haiku: 1, sonnet: 3, opus: 5 }
const unitsOf = calls => calls.reduce((s, c) => s + (WEIGHTS[c.opts.model] || 0), 0)
const twoLanes = id => ({ ...pickOf(id), next: [{ ...TASK, id }, { ...TASK, id: `${id}d`, lane: 'docs' }] })
const builds = r => r.calls.filter(c => /^(developer|document-author):/.test(c.opts.label)).length

test('TB-38 with no budget the run reports units spent and trims nothing', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [twoLanes('T-1'), DONE] }), developer: BUILT, 'document-author': BUILT, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(builds(r), 2)
  assert.equal(r.result.stats.units_spent, unitsOf(r.calls))
  assert.equal(r.result.stats.budget, null)
})

test('TB-38 an unknown budget preset ends with an error before any agent call', async () => {
  const r = await runScript({ tasks: 'T.md', profile: 'P.md', budget: 'huge' }, {})
  assert.equal(r.result.status, 'error')
  assert.match(r.result.message, /budget/)
  assert.equal(r.calls.length, 0)
})

test('TB-38 a budget too small for one task ends the run with budget spent before a build', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED, budget: 10 },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [twoLanes('T-1'), DONE] }), developer: BUILT, 'document-author': BUILT, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(r.result.status, 'budget spent')
  assert.equal(builds(r), 0)
  assert.ok(r.logs.some(l => /budget/.test(l)))
})

test('TB-38 a tight budget builds fewer tasks in parallel before it stops', async () => {
  const free = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [twoLanes('T-1'), DONE] }), developer: BUILT, 'document-author': BUILT, qa: PASS, pm: KEEP, em: EM_OK },
  )
  const beforeBuild = unitsOf(free.calls.slice(0, free.calls.findIndex(c => /^(developer|document-author):/.test(c.opts.label))))
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED, budget: beforeBuild + 60 },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [twoLanes('T-1'), twoLanes('T-2'), DONE] }), developer: BUILT, 'document-author': BUILT, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(builds(r), 1)
  assert.ok(r.logs.some(l => /budget: picked 1 of 2/.test(l)), r.logs.join('\n'))
  assert.equal(r.result.status, 'budget spent')
  assert.ok(r.result.stats.units_spent <= r.result.stats.budget)
})

test('TB-37 a replan limit that is not a whole number above 0 ends with an error', async () => {
  for (const bad of [0, -1, 2.5, 'two']) {
    const r = await runScript({ tasks: 'T.md', profile: 'P.md', maxReplans: bad }, {})
    assert.equal(r.result.status, 'error')
    assert.equal(r.calls.length, 0)
  }
})

test('TB-38 a budget preset also sets the replan limits', async () => {
  const e = outsideEdits()
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED, budget: 'low' },
    { orchestrator: orch({ print: e.print, picks: manyPicks(5) }), developer: e.build, qa: PASS, pm: KEEP, em: EM_OK },
  )
  assert.equal(r.result.stats.budget, 400)
  assert.equal(r.result.stats.replans, 2)
  assert.match(r.result.status, /^waiting for owner:/)
})

const unquoted = cmd => cmd.replace(/'\\''/g, '').replace(/'[^']*'/g, '')
test('TB-36 each command that the orchestrator runs is one devkit_tasks call with no shell syntax', async () => {
  const approvals = [...PASSED, { stop: 'after a replan', person: 'owner' }]
  const r = await runScript(
    { tasks: 'plan/T.md', profile: 'P.md', resumed: true, approvals, pluginRoot: "/opt/it's/team-build/" },
    { orchestrator: orch({ print: () => printText('2', '1') }), pm: { decisions: [{ item: 'T-1', action: 'cut', reason: 'gone' }], handover: false } },
  )
  const runs = r.calls.filter(c => c.prompt.startsWith('You are the orchestrator') && c.prompt.includes('Run this exact command once'))
  const commands = runs.map(c => c.prompt.split('\n\n').pop())
  assert.ok(commands.length >= 3)
  for (const cmd of commands) {
    assert.ok(cmd.startsWith("PYTHONPATH='/opt/it'\\''s/team-build/src' python3 -m devkit_tasks "), cmd)
    assert.doesNotMatch(unquoted(cmd), /[|&;<>()$`\n]/, cmd)
  }
})

const READ_TASK = { ...TASK, reads: ['AGENTS.md', 'src/pay/AGENTS.md', 'docs/spec/pay.md'] }
const READ_PICK = { ...DONE, finished: false, open_count: 1, next: [READ_TASK] }

test('AT-03 the EM fills the reads list of each task from the context pack', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', approvals: [], contextRoot: '/opt/house-rules/' },
    { orchestrator: PROFILE, pm: { decisions: [], handover: false } },
  )
  const em = r.calls.find(c => c.opts.label === 'em:validate')
  assert.ok(em, labels(r).join())
  assert.match(em.prompt, /reads list/)
  assert.ok(em.prompt.includes(`"PYTHONPATH='/opt/house-rules/src' python3 -m devkit_context for <files of the task> --req <requirement ID>"`), em.prompt)
  assert.deepEqual(em.opts.schema.properties.tasks.items.required.slice(-1), ['reads'])
})

test('AT-04 the builder prompt gives the reads list first and the QA prompt asks for validate and check', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    { orchestrator: orch({ print: () => printText('1', '1'), picks: [READ_PICK, DONE] }), developer: { ...BUILT, files: ['docs/x.md'] }, qa: { pass: true, failures: [], handover: false }, pm: { decisions: [], handover: false } },
  )
  const build = r.calls.find(c => c.opts.label === 'developer:T-1')
  assert.match(build.prompt, /Reads \(read these first, in order\): AGENTS\.md, src\/pay\/AGENTS\.md, docs\/spec\/pay\.md\n/)
  const qa = r.calls.find(c => c.opts.label === 'qa:T-1')
  assert.match(qa.prompt, /python3 -m devkit_context validate <path>/)
  assert.match(qa.prompt, /python3 -m devkit_context check/)
  assert.match(qa.prompt, /Changed files: \["docs\/x\.md"\]/)
})

test('AT-05 the run reports the share of needed reads from the read counts of the answers', async () => {
  const r = await runScript(
    { tasks: 'T.md', profile: 'P.md', resumed: true, approvals: PASSED },
    {
      orchestrator: orch({ print: () => printText('1', '1'), picks: [READ_PICK, DONE] }),
      developer: { ...BUILT, pack_reads: 3, extra_reads: 1, stale_cited: 1 },
      qa: { pass: true, failures: [], handover: false, pack_reads: 3, extra_reads: 1 },
      pm: { decisions: [], handover: false },
    },
  )
  const s = r.result.stats
  assert.deepEqual([s.pack_reads, s.extra_reads, s.stale_cited, s.needed_read_share], [6, 2, 1, 0.75])
  const build = r.calls.find(c => c.opts.label === 'developer:T-1')
  assert.deepEqual(build.opts.schema.required.slice(-3), ['pack_reads', 'extra_reads', 'stale_cited'])
})

test('AT-05 a run with no read counts has no share', async () => {
  const r = await runScript({ tasks: 'T.md', profile: 'P.md', approvals: [] }, { orchestrator: PROFILE })
  assert.equal(r.result.stats.needed_read_share, null)
  assert.equal(r.result.stats.pack_reads, 0)
})
