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
  const logCall = r.calls.find(c => c.prompt.includes('make log'))
  assert.ok(logCall)
  assert.ok(logCall.prompt.includes('after the plan'))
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
