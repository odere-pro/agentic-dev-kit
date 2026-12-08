export const meta = {
  name: 'team-build',
  description: 'Role team (orchestrator, product manager, engineering manager, compliance, privacy, developer, author, QA) works a task file until no task is open',
  whenToUse: 'Build a project with the role agents. Args: tasks (task file path) and profile (PROFILE.md path) are required.',
  phases: [
    { title: 'Plan', detail: 'PM validates tasks, EM writes specs and AC, both agree' },
    { title: 'Build', detail: 'one task for each lane: build, QA, fix rounds' },
    { title: 'Review', detail: 'PM, EM, compliance, privacy and reviewer check each closed phase; PM triages follow-ups' },
    { title: 'Finish', detail: 'return the run numbers' },
  ],
}

const STOPS = Object.freeze(['after the plan', 'before the close'])

const named = value => typeof value === 'string' && value.trim().length > 0

function acceptedApproval(stop, approvals) {
  const list = Array.isArray(approvals) ? approvals : []
  return list.find(a => a && a.stop === stop && named(a.person)) || null
}

function stopDecision(stop, approvals) {
  const approval = acceptedApproval(stop, approvals)
  if (approval) return { proceed: true, status: 'continue', approval }
  return { proceed: false, status: `waiting for owner: ${stop}`, approval: null }
}

async function passStop(stop, approvals, worklogAdd) {
  const decision = stopDecision(stop, approvals)
  if (decision.proceed) await worklogAdd(decision.approval)
  return decision
}

const A = args || {}
const missingArgs = ['tasks', 'profile'].filter(k => !named(A[k]))
if (missingArgs.length) return { status: 'error', message: `missing required arg: ${missingArgs.join(', ')}. Pass tasks (task file path) and profile (PROFILE.md path).` }

const TASKS = A.tasks
const PROFILE = A.profile
const MAX_ROUNDS = A.maxRounds || 30
const APPROVALS = A.approvals || []
const RESUMED = !!A.resumed
const SYNC_ROUNDS = 2
const stats = { runs: 0, handovers: 0, sendbacks: 0, rounds: 0, blocked: 0, followups_added: 0, sync_rounds: 0, unresolved: 0 }
const ROLE_MODEL = { orchestrator: 'sonnet', 'product-manager': 'opus', 'engineering-manager': 'opus', 'compliance-officer': 'opus', 'privacy-officer': 'opus', developer: 'sonnet', 'document-author': 'sonnet', qa: 'haiku', reviewer: 'opus', tester: 'sonnet' }
const ROLE_TYPE = { 'compliance-officer': 'reg-check:compliance-officer', reviewer: 'house-rules:reviewer', tester: 'house-rules:tester' }
const typeOf = role => ROLE_TYPE[role] || `team-build:${role}`
const READ_ONLY = new Set(['product-manager', 'engineering-manager', 'compliance-officer', 'privacy-officer', 'qa', 'reviewer'])
const missingTypes = new Set()
let audience = ''
const common = () => `Profile: ${PROFILE}. Task file: ${TASKS}.` + (audience ? ` Audience: ${audience}.` : '') + ' Answer in Simplified Technical English. Never put a fixture or data value in a message; use counts and paths.'

const HO = { handover: { type: 'boolean' }, handover_note: { type: 'string' } }
const S = (props, req) => ({ type: 'object', properties: { ...props, ...HO }, required: [...req, 'handover'] })
const STRS = { type: 'array', items: { type: 'string' } }
const LANE = { type: 'string', enum: ['code', 'docs', 'qa'] }
const FOLLOW = { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, lane: LANE, reason: { type: 'string' }, ac: STRS }, required: ['title', 'lane', 'reason', 'ac'] } }
const TASK = { type: 'object', properties: { id: { type: 'string' }, lane: LANE, phase: { type: 'string' }, title: { type: 'string' }, spec: { type: 'string' }, ac: STRS }, required: ['id', 'lane', 'phase', 'title', 'spec', 'ac'] }
const PROFILE_INFO = S({ audience: { type: 'string' }, log_command: { type: 'string' } }, ['audience', 'log_command'])
const BUILD = S({ done: { type: 'boolean' }, summary: { type: 'string' }, files: STRS, follow_ups: FOLLOW }, ['done', 'summary', 'files', 'follow_ups'])
const QA = S({ pass: { type: 'boolean' }, failures: { type: 'array', items: { type: 'object', properties: { ac: { type: 'string' }, command: { type: 'string' }, tail: { type: 'string' }, fix: { type: 'string' } }, required: ['ac', 'fix'] } }, needs_tester: { type: 'boolean' } }, ['pass', 'failures'])
const ORCH = S({ finished: { type: 'boolean' }, blocked_on_owner: { type: 'string' }, next: { type: 'array', items: TASK }, closed_phases: STRS, open_count: { type: 'number' } }, ['finished', 'next', 'open_count'])
const REVIEW = S({ ok: { type: 'boolean' }, issues: STRS, follow_ups: FOLLOW, checked: STRS }, ['ok', 'issues', 'follow_ups'])
const TRIAGE = S({ decisions: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, action: { type: 'string', enum: ['add', 'cut', 'split', 'keep'] }, reason: { type: 'string' }, lane: { type: 'string' }, ac: STRS }, required: ['item', 'action', 'reason'] } } }, ['decisions'])
const SYNC = S({ agree: { type: 'boolean' }, objections: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, issue: { type: 'string' }, fix: { type: 'string' } }, required: ['item', 'issue', 'fix'] } } }, ['agree', 'objections'])
const SPECS = S({ tasks: { type: 'array', items: TASK }, checked: STRS }, ['tasks'])
const DONE_ROW = S({ done: { type: 'boolean' } }, ['done'])

async function run(role, prompt, schema, label, ph) {
  let note = ''
  for (let i = 0; i < 4; i++) {
    const card = `You are the ${role} of the team. Read the profile first, then follow your role card.` +
      (READ_ONLY.has(role) ? ' You must not edit or write any file.' : '')
    const p = `${card}\n${common()}\n\n${prompt}` + (note ? `\n\nHANDOVER NOTE from the previous ${role} copy. Continue from here. Do not redo done work. Do not hand over again.\n${note}` : '')
    const opts = { model: ROLE_MODEL[role], schema, label: `${label}${i ? ' #' + (i + 1) : ''}`, phase: ph }
    let r
    try {
      r = await agent(p, { ...opts, agentType: missingTypes.has(role) ? 'general-purpose' : typeOf(role) })
    } catch (e) {
      if (missingTypes.has(role)) throw e
      missingTypes.add(role)
      log(`agent type ${typeOf(role)} not loaded in this session; using general-purpose with the role card`)
      r = await agent(p, { ...opts, agentType: 'general-purpose' })
    }
    stats.runs++
    if (!r) return null
    if (!r.handover) return r
    stats.handovers++
    log(`${label}: context handover to a new ${role} copy`)
    note = r.handover_note || '(no note)'
  }
  return null
}

const acList = t => '- ' + (t.ac || []).join('\n- ')
const BUILDER = { code: 'developer', docs: 'document-author' }

async function runTask(t) {
  const builder = BUILDER[t.lane] || null
  const res = { id: t.id, title: t.title, lane: t.lane, phase: t.phase, done: false, sendbacks: 0, follow_ups: [], summary: '' }
  let fails = null
  for (let round = 0; round < 3; round++) {
    if (builder) {
      const bp = round === 0
        ? `Build task ${t.id}: ${t.title}.\nSpec: ${t.spec}\nAcceptance criteria:\n${acList(t)}`
        : `Fix round ${round} for task ${t.id}: ${t.title}. QA sent it back. Fix each failure, then run the checks again.\nFailures: ${JSON.stringify(fails)}\nAcceptance criteria:\n${acList(t)}`
      const b = await run(builder, bp, BUILD, `${builder}:${t.id}`, 'Build')
      if (!b) break
      res.summary = b.summary
      res.follow_ups.push(...(b.follow_ups || []))
    }
    const q = await run('qa', `Check task ${t.id}: ${t.title} (lane ${t.lane}).\nAcceptance criteria:\n${acList(t)}`, QA, `qa:${t.id}`, 'Build')
    if (!q) break
    if (q.pass) {
      res.done = true
      if (q.needs_tester) await run('tester', `Write the outcome tests for task ${t.id}: ${t.title}. Each Must of the task needs one test through its entry point with a fake model.`, BUILD, `tester:${t.id}`, 'Build')
      break
    }
    fails = q.failures
    if (!builder) { res.follow_ups.push(...fails.map(f => ({ title: `Fix: ${f.ac}`, lane: 'code', reason: f.fix, ac: [f.ac] }))); break }
    if (round < 2) { res.sendbacks++; stats.sendbacks++; log(`qa:${t.id} sent the task back to ${builder} (${fails.length} failures)`) }
  }
  if (!res.done && builder) { res.blocked = fails; stats.blocked++ }
  return res
}

const seenFollow = new Set()
const fkey = x => String(x.title || x.item || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()
async function triage(itemsIn, why) {
  const items = itemsIn.filter(x => !x.title || !seenFollow.has(fkey(x)))
  if (itemsIn.length > items.length) log(`dropped ${itemsIn.length - items.length} repeated follow-ups`)
  if (!items.length) return []
  const tri = await run('product-manager', `Triage these items (${why}). Cut by the cut order of the profile and never cut its never-cut line. For each: add, cut, split or keep, with one reason. For add or split, give the lane and the acceptance criteria.\nItems: ${JSON.stringify(items)}`, TRIAGE, 'pm:triage', 'Review')
  let out = tri ? tri.decisions : []
  for (let k = 0; k < SYNC_ROUNDS && out.length; k++) {
    const em = await run('engineering-manager', `Check these PM triage decisions (${why}) against the design sources and the hard rules of the profile. Set agree: true if you accept all. Else give one objection per decision, with the fix.\nDecisions: ${JSON.stringify(out)}`, SYNC, 'em:sync', 'Review')
    stats.sync_rounds++
    if (!em || em.agree) break
    const again = await run('product-manager', `The EM objects to some of your triage decisions. Decide again (add, cut, split or keep). Accept each objection or give the reason you keep your decision.\nYour decisions: ${JSON.stringify(out)}\nEM objections: ${JSON.stringify(em.objections)}`, TRIAGE, 'pm:retriage', 'Review')
    if (again) out = again.decisions
    if (k === SYNC_ROUNDS - 1) { stats.unresolved++; log(`pm and em did not agree on triage (${why}); PM decision stands`) }
  }
  out.filter(d => d.action === 'add' || d.action === 'split').forEach(d => seenFollow.add(fkey(d)))
  return out
}

let logCommand = ''
const logStop = async approval => {
  if (!named(logCommand)) return
  await run('orchestrator', `Run this log command of the profile with the stop name as its last argument: ${logCommand} "owner approval: ${approval.stop}". The person is ${approval.person}. Return done: true.`, DONE_ROW, `orchestrator:log:${approval.stop}`, 'Plan')
}
const atStop = async stop => {
  const d = await passStop(stop, APPROVALS, logStop)
  return d.proceed ? null : { status: d.status, stats }
}

const info = await run('orchestrator', `Read the profile. Return its audience as one line and its log command ("" if the section is empty). Edit no file.`, PROFILE_INFO, 'orchestrator:profile', 'Plan')
if (!info) return { status: 'error', message: `could not read the profile: ${PROFILE}`, stats }
audience = info.audience || ''
logCommand = info.log_command || ''

phase('Plan')
let planNote = ''
if (!A.skipPlan) {
  const tri = await run('product-manager', `Validate the initial task list in ${TASKS}. For each task: keep, cut, split, or add a missing task. Check that each task lists all its acceptance criteria; give the missing ones.`, TRIAGE, 'pm:validate', 'Plan')
  let specs = await run('engineering-manager', `Read ${TASKS} and the PM decisions below. For each open task, write the spec (files, requirement IDs, entry point) and the full acceptance criteria. Name each decision or hard rule that you checked.\nPM decisions: ${JSON.stringify(tri ? tri.decisions : [])}`, SPECS, 'em:spec', 'Plan')
  let agreed = false
  for (let k = 0; k < SYNC_ROUNDS && specs; k++) {
    const pm = await run('product-manager', `Check the EM specs below against your triage decisions, the product fit and the owner decisions in ${TASKS}. Each AC must be provable. Set agree: true if you approve the plan. Else give one objection per task, with the fix.\nYour decisions: ${JSON.stringify(tri ? tri.decisions : [])}\nEM specs: ${JSON.stringify(specs.tasks || [])}`, SYNC, 'pm:sync', 'Plan')
    stats.sync_rounds++
    if (!pm || pm.agree) { agreed = !!pm; break }
    const rev = await run('engineering-manager', `The PM objects to parts of your specs. Revise the specs. Accept each objection, or keep your spec and give the hard rule that forces it. Return the full task list.\nYour specs: ${JSON.stringify(specs.tasks || [])}\nPM objections: ${JSON.stringify(pm.objections || [])}`, SPECS, 'em:revise', 'Plan')
    if (rev) specs = rev
  }
  if (!agreed) { stats.unresolved++; log('pm and em did not fully agree on the plan; the last EM specs stand') }
  log(`plan: pm and em ${agreed ? 'agree' : 'do not fully agree'}`)
  if (!RESUMED) planNote = `Apply the PM decisions and replace each task's Do and AC with the EM spec.\nPM: ${JSON.stringify(tri ? tri.decisions : [])}\nEM: ${JSON.stringify(specs ? specs.tasks || [] : [])}`
}

const planStop = await atStop('after the plan')
if (planStop) return planStop

let results = []
let accepted = []
let status = 'stopped'
for (let round = 0; round < MAX_ROUNDS; round++) {
  stats.rounds++
  phase('Build')
  const o = await run('orchestrator',
    `Update ${TASKS} and pick the next tasks.\n` + (planNote ? planNote + '\n' : '') +
    `Results of the last round: ${JSON.stringify(results.map(r => ({ id: r.id, done: r.done, blocked: r.blocked || null })))}\n` +
    `Accepted follow-ups (add each as a new task): ${JSON.stringify(accepted)}\n` +
    'Steps: remove each done task; keep a blocked task and write its failures under it; add the accepted follow-ups; pick at most one ready task per lane of the profile. A task is ready when each task it waits on is gone from the file. open_count counts every open task. Set finished: true only when the task file holds no open task. ' +
    'Return closed_phases: each phase that had tasks before this update and has none now. If a ready task waits on an owner step, say so in blocked_on_owner.',
    ORCH, 'orchestrator', 'Build')
  planNote = ''; accepted = []
  if (!o) { status = 'orchestrator failed'; break }
  let reviewFollow = []
  if (o.closed_phases && o.closed_phases.length) {
    const done = results.filter(r => r.done).map(r => `${r.id}: ${r.summary}`).join('\n') || '(see the log)'
    const ask = `Review the closed phase(s) ${o.closed_phases.join(', ')}. Done tasks of the last round:\n${done}`
    const reviews = await parallel([
      () => run('product-manager', `${ask}\nCheck product fit for the audience of the profile, and that each AC was met.`, REVIEW, 'pm:review', 'Review'),
      () => run('engineering-manager', `${ask}\nCheck design drift against the design sources and the hard rules of the profile.`, REVIEW, 'em:review', 'Review'),
      () => run('compliance-officer', `${ask}\nCheck the regulations that the project declares and the red lines of the profile. Give each broken line as a follow-up with its fix as the AC.`, REVIEW, 'compliance:review', 'Review'),
      () => run('privacy-officer', `${ask}\nTest each red line of the profile with its proof command. Give each broken line as a follow-up with its fix as the AC.`, REVIEW, 'privacy:review', 'Review'),
      () => run('reviewer', `${ask}\nReview the diff of the phase. Give each defect as a follow-up with its fix as the AC.`, REVIEW, 'reviewer:review', 'Review'),
    ])
    reviewFollow = reviews.flatMap(r => (r ? r.follow_ups : []))
  }
  const required = o.next
  const isFinished = o.finished || (o.open_count === 0 && !required.length)
  if (isFinished) {
    const d = await triage(reviewFollow, 'follow-ups from the phase reviews')
    accepted = d.filter(x => x.action === 'add' || x.action === 'split')
    stats.followups_added += accepted.length
    if (accepted.length) { results = []; log(`review added ${accepted.length} follow-ups; loop goes on`); continue }
    status = 'finished'; break
  }
  if (!o.next.length) {
    if (reviewFollow.length) {
      const d = await triage(reviewFollow, 'follow-ups from the phase reviews')
      accepted = d.filter(x => x.action === 'add' || x.action === 'split')
      stats.followups_added += accepted.length
      if (accepted.length) { results = []; continue }
    }
    status = o.blocked_on_owner ? `blocked on owner: ${o.blocked_on_owner}` : 'stalled: no ready task'; break
  }
  results = (await parallel(o.next.map(t => () => runTask(t)))).filter(Boolean)
  let follow = results.flatMap(r => r.follow_ups).concat(reviewFollow)
  const blocked = results.filter(r => r.blocked)
  if (blocked.length) follow = follow.concat(blocked.map(b => ({ title: `Blocked after 2 send-backs: task ${b.id} ${b.title}`, lane: b.lane, reason: 'cut or split it by the cut order of the profile', ac: [] })))
  const decisions = await triage(follow, 'follow-ups from the builders, QA and the reviews')
  accepted = decisions.filter(d => d.action === 'add' || d.action === 'split')
  stats.followups_added += accepted.length
  log(`round ${round + 1}: ${results.filter(r => r.done).length} done, ${blocked.length} blocked, ${accepted.length} follow-ups accepted`)
}

const closeStop = await atStop('before the close')
if (closeStop) return closeStop

phase('Finish')
return { status, stats }
