import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { STOPS, stopDecision, passStop } from './stop.mjs'

const fakeLog = () => {
  const rows = []
  return { rows, add: async approval => { rows.push(approval) } }
}

test('TB-29 has 3 stops: after the plan, before the close and after a replan', () => {
  assert.deepEqual([...STOPS], ['after the plan', 'before the close', 'after a replan'])
})

for (const stop of STOPS) {
  test(`TB-16 no answer ends the run with waiting status (${stop})`, () => {
    const decision = stopDecision(stop, undefined)
    assert.equal(decision.proceed, false)
    assert.equal(decision.status, `waiting for owner: ${stop}`)
  })

  test(`TB-16 approval with stop and person continues (${stop})`, async () => {
    const log = fakeLog()
    const decision = await passStop(stop, [{ stop, person: 'owner' }], log.add)
    assert.equal(decision.proceed, true)
    assert.equal(log.rows.length, 1)
  })

  test(`TB-16 approval with stop but no person does not continue (${stop})`, async () => {
    const log = fakeLog()
    for (const approvals of [[{ stop }], [{ stop, person: '  ' }]]) {
      const decision = await passStop(stop, approvals, log.add)
      assert.equal(decision.proceed, false)
      assert.equal(decision.status, `waiting for owner: ${stop}`)
    }
    assert.equal(log.rows.length, 0)
  })
}

test('TB-16 approval for another stop does not continue', () => {
  const decision = stopDecision('before the close', [{ stop: 'after the plan', person: 'owner' }])
  assert.equal(decision.proceed, false)
})

test('TB-17 one log call for each accepted approval', async () => {
  const log = fakeLog()
  const approvals = STOPS.map(stop => ({ stop, person: 'owner' }))
  for (const stop of STOPS) await passStop(stop, approvals, log.add)
  assert.equal(log.rows.length, STOPS.length)
})

test('TB-18 team-build.js holds the same stop code as stop.mjs, with no import', async () => {
  const here = new URL('.', import.meta.url)
  const stop = (await readFile(new URL('stop.mjs', here), 'utf8')).replaceAll('export ', '').trim()
  const team = await readFile(new URL('team-build.js', here), 'utf8')
  assert.ok(team.includes(stop))
  assert.ok(!/^import /m.test(team))
})
