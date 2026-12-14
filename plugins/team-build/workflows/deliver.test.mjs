import test from 'node:test'
import assert from 'node:assert/strict'
import {
  verdict, nextRound, cardFits, followUpAllowed, pushDecision, blockedEntry, PHASE_STEPS, tasksRunner,
} from './deliver.js'

test('TB-03 phase has four steps in order', () => {
  assert.deepEqual(PHASE_STEPS, ['design', 'implement', 'verify', 'push'])
})

test('TB-03 verdict passes only when every exit code is 0', () => {
  assert.equal(verdict([0, 0, 0]), 'pass')
  assert.equal(verdict([0, 1]), 'fail')
})

test('TB-03 verdict fails on empty or non-numeric exit codes', () => {
  assert.equal(verdict([]), 'fail')
  assert.equal(verdict(['0']), 'fail')
  assert.equal(verdict(undefined), 'fail')
})

test('TB-04 failed task gets a fix round until two rounds are used', () => {
  assert.deepEqual(nextRound({ round: 0, exitCodes: [1] }), { action: 'fix', round: 1 })
  assert.deepEqual(nextRound({ round: 1, exitCodes: [2] }), { action: 'fix', round: 2 })
})

test('TB-04 failed task after two fix rounds is blocked', () => {
  assert.deepEqual(nextRound({ round: 2, exitCodes: [1] }), { action: 'blocked', round: 2 })
})

test('TB-04 passing task is done at any round', () => {
  assert.equal(nextRound({ round: 1, exitCodes: [0] }).action, 'done')
})

test('TB-04 follow-up needs a failed acceptance command', () => {
  assert.equal(followUpAllowed([0, 0]), false)
  assert.equal(followUpAllowed([0, 3]), true)
  assert.equal(followUpAllowed([]), false)
})

test('TB-04 blocked entry names the task and the failed codes', () => {
  const text = blockedEntry({ id: 'KIT-T4', exitCodes: [0, 1] })
  assert.match(text, /KIT-T4/)
  assert.match(text, /0, 1/)
})

test('TB-02 card of 40 lines fits and 41 lines does not', () => {
  assert.equal(cardFits(Array(40).fill('x').join('\n')), true)
  assert.equal(cardFits(Array(41).fill('x').join('\n')), false)
})

test('TB-05 push is refused without push true', () => {
  const d = pushDecision({ push: false, remote: 'origin', scanCodes: [0, 0, 0] })
  assert.equal(d.allowed, false)
  assert.match(d.reason, /push/)
})

test('TB-05 push is refused without a remote', () => {
  assert.equal(pushDecision({ push: true, remote: '', scanCodes: [0, 0, 0] }).allowed, false)
})

test('TB-05 a failed scan stops the push', () => {
  const d = pushDecision({ push: true, remote: 'origin', scanCodes: [0, 1, 0] })
  assert.equal(d.allowed, false)
  assert.equal(d.ownerAsk, true)
})

test('TB-05 missing scans stop the push', () => {
  assert.equal(pushDecision({ push: true, remote: 'origin', scanCodes: [0, 0] }).allowed, false)
})

test('TB-05 push runs when flag, remote and three scans are clean', () => {
  assert.equal(pushDecision({ push: true, remote: 'origin', scanCodes: [0, 0, 0] }).allowed, true)
})

test('TB-06 only a failed push asks the owner', () => {
  assert.equal(pushDecision({ push: false, remote: '', scanCodes: [] }).ownerAsk, false)
  assert.equal(pushDecision({ push: true, remote: 'origin', scanCodes: [1, 0, 0] }).ownerAsk, true)
})

test('TB-36 the task commands run devkit_tasks from the plugin folder, quoted for one argument', () => {
  assert.equal(tasksRunner("/opt/it's/team-build/"), "PYTHONPATH='/opt/it'\\''s/team-build/src' python3 -m devkit_tasks")
  assert.equal(tasksRunner(undefined), 'python3 -m devkit_tasks')
})

test('AT-03 the designer fills the reads list from the context pack of the task', async () => {
  const { designAsk, contextRunner } = await import('./deliver.js')
  const ask = designAsk({ id: 'T1', card: 'docs/delivery/design/T1.md', req: 'PAY-01' }, contextRunner("/opt/it's/house-rules"))
  assert.ok(ask.includes(`"PYTHONPATH='/opt/it'\\''s/house-rules/src' python3 -m devkit_context for <paths of the task> --req 'PAY-01'"`), ask)
  assert.match(ask, /## Reads/)
  assert.equal(contextRunner(''), 'python3 -m devkit_context')
})

test('AT-05 the read counts add up and give the share of needed reads', async () => {
  const { addReads, readShare, NO_READS } = await import('./deliver.js')
  const total = [{ pack_reads: 3, extra_reads: 1, stale_cited: 1 }, null, { pack_reads: 'x', extra_reads: 3 }].reduce(addReads, NO_READS)
  assert.deepEqual(total, { pack_reads: 3, extra_reads: 4, stale_cited: 1 })
  assert.equal(readShare(total), 0.43)
  assert.equal(readShare(NO_READS), null)
})
