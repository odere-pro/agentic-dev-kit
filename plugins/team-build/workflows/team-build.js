export const meta = {
  name: 'team-build',
  description: 'Role team (orchestrator, product manager, engineering manager, compliance, privacy, developer, author, QA) works a task file until no task is open',
  whenToUse: 'Start it only from the team-run skill, which asks for the profile and the owner approvals. Args: tasks (task file path) and profile (PROFILE.md path) are required. pluginRoot (the team-build plugin folder) makes the task commands run from it.',
  phases: [
    { title: 'Plan', detail: 'PM validates tasks, EM writes specs and AC, both agree' },
    { title: 'Build', detail: 'one task for each lane: build, QA, fix rounds' },
    { title: 'Review', detail: 'PM, EM, compliance, privacy and reviewer check each closed phase; PM triages follow-ups' },
    { title: 'Finish', detail: 'return the run numbers' },
  ],
}


const STOPS = Object.freeze(['after the plan', 'before the close', 'after a replan'])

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

async function passStop(stop, approvals, logAdd) {
  const decision = stopDecision(stop, approvals)
  if (decision.proceed) await logAdd(decision.approval)
  return decision
}

const HEX = /^[0-9a-f]{7,64}$/
const shq = s => `'${String(s).replace(/'/g, `'\\''`)}'`
const norm = p => String(p).trim().replace(/^\.\//, '')
const blankPrint = () => ({ head: '', dirty: {}, files: {}, committed: [] })
const MAX_LISTED = 20

function sourcePaths(list) {
  const ok = p => typeof p === 'string' && p.trim() !== '' && !/[\r\n]/.test(p)
  return (Array.isArray(list) ? list : []).filter(ok).map(norm).slice(0, 50)
}

function tasksRunner(pluginRoot) {
  return typeof pluginRoot === 'string' && pluginRoot.trim() ? `PYTHONPATH=${shq(pluginRoot.trim().replace(/\/+$/, '') + '/src')} python3 -m devkit_tasks` : 'python3 -m devkit_tasks'
}

function printCommand({ runner = tasksRunner(''), files = [], state = '', base = '', version = 0, pending = '', save = false }) {
  const saving = save && state ? ['--version', String(Number(version) || 0), ...(pending ? ['--pending', pending] : []), '--save'] : []
  const opts = [...(state ? ['--state', state] : []), ...(HEX.test(base) ? ['--base', base] : []), ...saving]
  return [runner, 'print', ...[...opts, '--', ...files].map(shq)].join(' ')
}

function readLine(line, into) {
  const [tag, ...rest] = line.split(' ')
  if (tag === 'HEAD') return { ...into, head: rest[0] || '' }
  if (tag === 'DIRTY' && rest.length > 1) return { ...into, dirty: { ...into.dirty, [rest.slice(1).join(' ')]: rest[0] } }
  if (tag === 'FILE' && rest.length > 1) return { ...into, files: { ...into.files, [rest.slice(1).join(' ')]: rest[0] } }
  if (tag === 'COMMITTED' && rest.length) return { ...into, committed: [...into.committed, rest.join(' ')] }
  return into
}

function parsePrint(text) {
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

function diffPrints(before, after, kinds, ignore = []) {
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

function sourcesMoved(before, after) {
  if (!before || !after) return false
  return changedKeys(before.files, after.files).length > 0
}

function externalCode(changes, ownFiles) {
  const own = new Set((ownFiles || []).map(norm))
  return { ...changes, code: changes.code.filter(p => !own.has(p)) }
}

function needsReplan(changes) {
  return changes.requirements.length + changes.design.length + changes.code.length > 0
}

function isLargeReplan(decisions, doneIds) {
  const done = (doneIds || []).map(String)
  const isDone = item => done.some(id => item === id || (item.startsWith(id) && !/[A-Za-z0-9-]/.test(item.charAt(id.length))))
  return (decisions || []).some(d => d.action === 'cut' || d.red_line === true || (d.action !== 'keep' && isDone(String(d.item || ''))))
}

function planHeader(version, changes, changeFile) {
  if (!version) return ''
  if (!changes) return `Plan version ${version}.`
  const n = k => (changes[k] || []).length
  return `Plan version ${version}. The plan changed (requirements ${n('requirements')}, design ${n('design')}, code ${n('code')} paths). Read version ${version} in ${changeFile} before you act. Keep work that fits the new acceptance criteria. Remove work that conflicts with them.`
}

function planEntry(version, why, changes, decisions) {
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

function printLines(print, version, pending) {
  return [
    `VERSION ${Number(version) || 0}`,
    ...(pending ? [`PENDING ${pending}`] : []),
    `HEAD ${print.head}`,
    ...Object.entries(print.dirty).map(([p, h]) => `DIRTY ${h} ${p}`),
    ...Object.entries(print.files).map(([p, h]) => `FILE ${h} ${p}`),
  ]
}

function writeCommand(runner, path, lines, append) {
  return [runner, 'write', ...[...(append ? ['--append'] : []), '--', path, ...lines].map(shq)].join(' ')
}

function contextRunner(contextRoot) {
  return typeof contextRoot === 'string' && contextRoot.trim() ? `PYTHONPATH=${shq(contextRoot.trim().replace(/\/+$/, '') + '/src')} python3 -m devkit_context` : 'python3 -m devkit_context'
}

const countOf = v => (Number.isInteger(v) && v >= 0 ? v : 0)
function addReads(into, answer) {
  for (const k of ['pack_reads', 'extra_reads', 'stale_cited']) into[k] += countOf(answer[k])
  const all = into.pack_reads + into.extra_reads
  into.needed_read_share = all ? Math.round((into.pack_reads / all) * 100) / 100 : null
}

const A = args || {}
const missingArgs = ['tasks', 'profile'].filter(k => !named(A[k]))
if (missingArgs.length) return { status: 'error', message: `missing required arg: ${missingArgs.join(', ')}. Pass tasks (task file path) and profile (PROFILE.md path).` }

const LIMIT_PRESETS = Object.freeze({
  low: { budget: 400, maxReplans: 2, replanStreak: 2 },
  medium: { budget: 1000, maxReplans: 4, replanStreak: 2 },
  large: { budget: 2000, maxReplans: 6, replanStreak: 3 },
})
const isCount = v => Number.isInteger(v) && v > 0
const preset = typeof A.budget === 'string' ? LIMIT_PRESETS[A.budget] : null
if (typeof A.budget === 'string' && !preset) return { status: 'error', message: `unknown budget preset: ${A.budget}. Use low, medium, large or a number of units.` }
if (A.budget !== undefined && !preset && !isCount(A.budget)) return { status: 'error', message: 'budget must be a preset name or a whole number of units above 0.' }
const badLimit = ['maxReplans', 'replanStreak'].find(k => A[k] !== undefined && !isCount(A[k]))
if (badLimit) return { status: 'error', message: `${badLimit} must be a whole number above 0.` }
const BUDGET = preset ? preset.budget : (A.budget ?? null)
const MAX_REPLANS = A.maxReplans ?? (preset ? preset.maxReplans : null)
const REPLAN_STREAK = A.replanStreak ?? (preset ? preset.replanStreak : null)
const WEIGHT = Object.freeze({ haiku: 1, sonnet: 3, opus: 5 })

const TASKS = A.tasks
const PROFILE = A.profile
const RUNNER = tasksRunner(A.pluginRoot)
const CONTEXT = contextRunner(A.contextRoot)
const MAX_ROUNDS = A.maxRounds || 30
const APPROVALS = A.approvals || []
const SKIP_PLAN = !!A.resumed || !!A.skipPlan
const SYNC_ROUNDS = 2
const QA_LANE_CHECKS = 3
const MAX_PHASE_REVIEWS = 2
const SAME_FOLLOW = 0.6
const MIN_WORDS = 3
const PLAN_DIR = TASKS.includes('/') ? TASKS.slice(0, TASKS.lastIndexOf('/') + 1) : ''
const STATE = named(A.state) ? A.state : `${PLAN_DIR}.team-run/plan-state.txt`
const CHANGES = `${PLAN_DIR}PLAN-CHANGES.md`
const BLOCKED = `${PLAN_DIR}BLOCKED.md`
const IGNORE = [STATE.includes('/') ? STATE.slice(0, STATE.lastIndexOf('/') + 1) : STATE, CHANGES, BLOCKED]
const stats = { runs: 0, handovers: 0, sendbacks: 0, rounds: 0, blocked: 0, stale: 0, replans: 0, followups_added: 0, sync_rounds: 0, unresolved: 0, units_spent: 0, budget: BUDGET, pack_reads: 0, extra_reads: 0, stale_cited: 0, needed_read_share: null }
const ROLE_MODEL = { orchestrator: 'sonnet', 'product-manager': 'opus', 'engineering-manager': 'opus', 'compliance-officer': 'opus', 'privacy-officer': 'opus', developer: 'sonnet', 'document-author': 'sonnet', qa: 'haiku', reviewer: 'opus', tester: 'sonnet' }
const ROLE_TYPE = { 'compliance-officer': 'reg-check:compliance-officer', reviewer: 'house-rules:reviewer', tester: 'house-rules:tester' }
const typeOf = role => ROLE_TYPE[role] || `team-build:${role}`
const READ_ONLY = new Set(['product-manager', 'engineering-manager', 'compliance-officer', 'privacy-officer', 'qa', 'reviewer'])
const missingTypes = new Set()
let audience = ''
let version = 0
let lastChanges = null
const common = () => `Profile: ${PROFILE}. Task file: ${TASKS}.` + (audience ? ` Audience: ${audience}.` : '') + (version ? ` ${planHeader(version, lastChanges, CHANGES)}` : '') + ` Task commands: ${RUNNER}. Run a gate, a proof or the log command of the profile only as "${RUNNER} run-gate --profile ${PROFILE} --lane <lane>", "run-proof --line <line>" or "run-log <text>" with the same prefix and --profile, never directly. Context command: ${CONTEXT}.` + ' Answer in Simplified Technical English. Never put a fixture or data value in a message; use counts and paths.'

const HO = { handover: { type: 'boolean' }, handover_note: { type: 'string' }, pack_reads: { type: 'integer' }, extra_reads: { type: 'integer' }, stale_cited: { type: 'integer' } }
const S = (props, req) => ({ type: 'object', properties: { ...props, ...HO }, required: [...req, 'handover', 'pack_reads', 'extra_reads', 'stale_cited'] })
const STRS = { type: 'array', items: { type: 'string' } }
const LANE = { type: 'string', enum: ['code', 'docs', 'qa'] }
const FOLLOW = { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, lane: LANE, reason: { type: 'string' }, ac: STRS }, required: ['title', 'lane', 'reason', 'ac'] } }
const TASK = { type: 'object', properties: { id: { type: 'string' }, lane: LANE, phase: { type: 'string' }, title: { type: 'string' }, spec: { type: 'string' }, ac: STRS, reads: STRS }, required: ['id', 'lane', 'phase', 'title', 'spec', 'ac', 'reads'] }
const PROFILE_INFO = S({ audience: { type: 'string' }, log_command: { type: 'string' }, product_sources: STRS, design_sources: STRS }, ['audience', 'log_command'])
const BUILD = S({ done: { type: 'boolean' }, summary: { type: 'string' }, files: STRS, follow_ups: FOLLOW }, ['done', 'summary', 'files', 'follow_ups'])
const QA = S({ pass: { type: 'boolean' }, failures: { type: 'array', items: { type: 'object', properties: { ac: { type: 'string' }, command: { type: 'string' }, tail: { type: 'string' }, fix: { type: 'string' } }, required: ['ac', 'fix'] } }, needs_tester: { type: 'boolean' } }, ['pass', 'failures'])
const ORCH = S({ finished: { type: 'boolean' }, blocked_on_owner: { type: 'string' }, next: { type: 'array', items: TASK }, closed_phases: STRS, open_count: { type: 'number' } }, ['finished', 'next', 'open_count'])
const REVIEW = S({ ok: { type: 'boolean' }, issues: STRS, follow_ups: FOLLOW, checked: STRS }, ['ok', 'issues', 'follow_ups'])
const TRIAGE = S({ decisions: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, action: { type: 'string', enum: ['add', 'cut', 'split', 'keep'] }, reason: { type: 'string' }, lane: { type: 'string' }, ac: STRS, red_line: { type: 'boolean' } }, required: ['item', 'action', 'reason'] } } }, ['decisions'])
const SYNC = S({ agree: { type: 'boolean' }, objections: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, issue: { type: 'string' }, fix: { type: 'string' } }, required: ['item', 'issue', 'fix'] } } }, ['agree', 'objections'])
const SPECS = S({ tasks: { type: 'array', items: TASK }, checked: STRS }, ['tasks'])
const DONE_ROW = S({ done: { type: 'boolean' } }, ['done'])
const SHELL = S({ stdout: { type: 'string' }, exit_code: { type: 'number' } }, ['stdout'])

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
    stats.units_spent += WEIGHT[opts.model] || 0
    if (!r) return null
    addReads(stats, r)
    if (!r.handover) return r
    stats.handovers++
    log(`${label}: context handover to a new ${role} copy`)
    note = r.handover_note || '(no note)'
  }
  return null
}

const shell = (cmd, label, ph) => run('orchestrator', `Run this exact command once with Bash from the repo root. Do not change it and run nothing else. Return its full stdout unchanged in stdout, and its exit code.\n\n${cmd}`, SHELL, `orchestrator:${label}`, ph)
let kinds = { requirements: [TASKS], design: [PROFILE] }
let lastPrint = null
let pending = ''
let ownFiles = []
const doneIds = new Set()
const phaseReviews = new Map()
const blockedIds = new Set()
const qaFails = new Map()
async function takePrint(label, ph, save) {
  const files = [...kinds.requirements, ...kinds.design]
  const r = await shell(printCommand({ runner: RUNNER, files, state: STATE, base: lastPrint ? lastPrint.head : '', version, pending, save }), label, ph)
  const p = parsePrint(r && r.stdout)
  if (!p) log(`${label}: no fingerprint; the change check is skipped`)
  return p
}

const READS_ASK = `Fill the reads list of each task from "${CONTEXT} for <files of the task> --req <requirement ID>": the path of each row, in the order of the output.`
const acList = t => '- ' + (t.ac || []).join('\n- ')
const readList = t => (Array.isArray(t.reads) && t.reads.length ? t.reads.join(', ') : `none; run "${CONTEXT} for <files of the task>"`)
const BUILDER = { code: 'developer', docs: 'document-author' }
const noResult = who => [{ ac: 'agent result', command: '', tail: '', fix: `the ${who} returned no result; read the log, then run the task again` }]
const blockedLines = b => [`- ${b.id} ${b.title}: blocked after ${b.failedChecks} failed QA checks (lane ${b.lane}, plan v${version}).`, ...(b.blocked || []).map(f => `  - ${f.ac}: ${f.fix}`)]

async function runTask(t) {
  const builder = BUILDER[t.lane] || null
  const res = { id: t.id, title: t.title, lane: t.lane, phase: t.phase, done: false, sendbacks: 0, failedChecks: 0, follow_ups: [], summary: '', files: [] }
  let fails = null
  let lost = false
  let spent = false
  for (let round = 0; round < 3; round++) {
    if (round > 0 && sourcesMoved(lastPrint, await takePrint(`print:${t.id}`, 'Build', false))) {
      res.stale = true; stats.stale++; log(`${t.id}: a source changed before fix round ${round}; the task waits for a replan`); break
    }
    if (builder) {
      const bp = round === 0
        ? `Build task ${t.id}: ${t.title}.\nSpec: ${t.spec}\nReads (read these first, in order): ${readList(t)}\nAcceptance criteria:\n${acList(t)}`
        : `Fix round ${round} for task ${t.id}: ${t.title}. QA sent it back. Fix each failure, then run the checks again.\nFailures: ${JSON.stringify(fails)}\nReads (read these first, in order): ${readList(t)}\nAcceptance criteria:\n${acList(t)}`
      const b = await run(builder, bp, BUILD, `${builder}:${t.id}`, 'Build')
      if (!b) { fails = noResult(builder); lost = true; break }
      res.summary = b.summary
      res.files.push(...(b.files || []))
      res.follow_ups.push(...(b.follow_ups || []))
    }
    const q = await run('qa', `Check task ${t.id}: ${t.title} (lane ${t.lane}). Run "${CONTEXT} validate <path>" on each document of the changed files and "${CONTEXT} check" on the tree; a FAIL finding fails the task.\nChanged files: ${JSON.stringify(res.files)}\nAcceptance criteria:\n${acList(t)}`, QA, `qa:${t.id}`, 'Build')
    if (!q) { fails = noResult('qa'); lost = true; break }
    if (q.pass) {
      res.done = true
      if (q.needs_tester) {
        const tb = await run('tester', `Write the outcome tests for task ${t.id}: ${t.title}. Each Must of the task needs one test through its entry point with a fake model.`, BUILD, `tester:${t.id}`, 'Build')
        if (tb) res.files.push(...(tb.files || []))
      }
      break
    }
    fails = q.failures
    res.failedChecks++
    if (!builder) {
      const n = (qaFails.get(t.id) || 0) + 1
      qaFails.set(t.id, n)
      res.failedChecks = n
      spent = n >= QA_LANE_CHECKS
      res.follow_ups.push(...fails.map(f => ({ title: `Fix: ${f.ac}`, lane: 'code', reason: f.fix, ac: [f.ac] })))
      break
    }
    if (round < 2) { res.sendbacks++; stats.sendbacks++; log(`qa:${t.id} sent the task back to ${builder} (${fails.length} failures)`) }
  }
  if (!res.done && !res.stale && (builder || lost || spent)) { res.blocked = fails; stats.blocked++ }
  return res
}

const STOP = new Set(['the', 'and', 'for', 'with', 'add', 'fix', 'task', 'that', 'this', 'each', 'when', 'from', 'into', 'its', 'are', 'not', 'all', 'new'])
const stem = w => (w.length > 3 && w.endsWith('s') ? w.slice(0, -1) : w)
const wordsOf = x => new Set(String([x.title || x.item || '', ...(x.ac || [])].join(' ')).toLowerCase().split(/[^a-z0-9]+/).filter(w => w.length > 2 && !STOP.has(w)).map(stem))
const fkey = x => String(x.title || x.item || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()
function overlap(a, b) {
  let n = 0
  for (const w of a) if (b.has(w)) n++
  return n / (a.size + b.size - n)
}
const sameFollow = (a, b) => a.key === b.key || (a.words.size >= MIN_WORDS && b.words.size >= MIN_WORDS && overlap(a.words, b.words) >= SAME_FOLLOW)
const followMark = x => ({ key: fkey(x), words: wordsOf(x) })
const seenFollow = []
function newFollowUps(itemsIn) {
  const kept = []
  const marks = []
  for (const x of itemsIn) {
    const m = followMark(x)
    if (!x.title || x.from === 'blocked') { kept.push(x); continue }
    if ([...seenFollow, ...marks].some(s => sameFollow(s, m))) continue
    kept.push(x)
    marks.push(m)
  }
  return kept
}
async function triage(itemsIn, why) {
  const items = newFollowUps(itemsIn)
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
  out.forEach(d => seenFollow.push(followMark(d)))
  items.filter(x => x.from !== 'blocked').forEach(x => seenFollow.push(followMark(x)))
  return out
}

async function planTasks(pmAsk, emAsk, tag) {
  const tri = await run('product-manager', pmAsk, TRIAGE, `pm:${tag}`, 'Plan')
  const decisions = tri ? tri.decisions : []
  let specs = await run('engineering-manager', `${emAsk}\nPM decisions: ${JSON.stringify(decisions)}`, SPECS, `em:${tag}`, 'Plan')
  let agreed = false
  for (let k = 0; k < SYNC_ROUNDS && specs; k++) {
    const pm = await run('product-manager', `Check the EM specs below against your triage decisions, the product fit and the owner decisions in ${TASKS}. Each AC must be provable. Set agree: true if you approve the plan. Else give one objection per task, with the fix.\nYour decisions: ${JSON.stringify(decisions)}\nEM specs: ${JSON.stringify(specs.tasks || [])}`, SYNC, 'pm:sync', 'Plan')
    stats.sync_rounds++
    if (!pm || pm.agree) { agreed = !!pm; break }
    const rev = await run('engineering-manager', `The PM objects to parts of your specs. Revise the specs. Accept each objection, or keep your spec and give the hard rule that forces it. Return the full task list.\nYour specs: ${JSON.stringify(specs.tasks || [])}\nPM objections: ${JSON.stringify(pm.objections || [])}`, SPECS, 'em:revise', 'Plan')
    if (rev) specs = rev
  }
  if (!agreed) { stats.unresolved++; log(`${tag}: pm and em did not fully agree; the last EM specs stand`) }
  const note = `Apply the PM decisions and replace each task's Do, AC and Reads with the EM spec. Write "plan v${version + 1}" on each task that you change. Open again a done task whose AC changed.\nPM: ${JSON.stringify(decisions)}\nEM: ${JSON.stringify(specs ? specs.tasks || [] : [])}`
  await run('orchestrator', `Apply this plan to ${TASKS}. Pick no task. Return done: true.\n${note}`, DONE_ROW, `orchestrator:apply:${tag}`, 'Plan')
  version++
  return decisions
}

let logCommand = ''
const logStop = async approval => {
  if (!named(logCommand)) return
  await shell([RUNNER, 'run-log', '--profile', shq(PROFILE), shq(`owner approval: ${approval.stop} (${approval.person})`)].join(' '), `log:${approval.stop}`, 'Plan')
}
const atStop = async stop => {
  const d = await passStop(stop, APPROVALS, logStop)
  return d.proceed ? null : { status: d.status, stats }
}
let replanApprovalUsed = false
const replanStop = async () => {
  if (replanApprovalUsed) return { status: 'waiting for owner: after a replan', stats }
  const s = await atStop('after a replan')
  if (!s) { replanApprovalUsed = true; pending = '' }
  return s
}

async function replan(why, changes, now) {
  stats.replans++
  phase('Plan')
  const head = `The plan changed ${why}. Changed paths: ${JSON.stringify(changes)}.`
  const decisions = await planTasks(
    `${head}\nRead the changed paths and ${TASKS}. Triage only the tasks, open or done, that a changed path touches. For each: keep, cut, split or add, and name the changed path in the reason. Set red_line: true when the change touches a red line of the profile.`,
    `${head}\nRespec only the tasks that the PM decisions below name. Give each the files, the requirement IDs, the entry point, the full acceptance criteria and the reads list. ${READS_ASK}`, 'replan')
  lastChanges = changes
  pending = isLargeReplan(decisions, [...doneIds]) ? 'after a replan' : ''
  await shell(writeCommand(RUNNER, CHANGES, planEntry(version, why, changes, decisions), true), 'write', 'Plan')
  await shell(writeCommand(RUNNER, STATE, printLines(now, version, pending), false), 'write', 'Plan')
  log(`replan v${version}: ${why}${pending ? ' (large: waits for the owner)' : ''}`)
  lastPrint = null
  return pending ? replanStop() : null
}

let replanRun = 0
const cost = role => WEIGHT[ROLE_MODEL[role]] || 0
const TRIAGE_COST = cost('product-manager') + SYNC_ROUNDS * (cost('engineering-manager') + cost('product-manager'))
const REVIEW_COST = ['product-manager', 'engineering-manager', 'compliance-officer', 'privacy-officer', 'reviewer'].reduce((s, r) => s + cost(r), 0) + TRIAGE_COST
const ROUND_COST = TRIAGE_COST + 4 * cost('orchestrator')
function taskCost(t) {
  const builder = BUILDER[t.lane]
  if (!builder) return cost('qa')
  return 3 * cost(builder) + 3 * cost('qa') + cost('tester') + 2 * cost('orchestrator')
}
function fitBudget(next, reviewing) {
  if (!BUDGET) return next
  let left = BUDGET - stats.units_spent - ROUND_COST - (reviewing ? REVIEW_COST : 0)
  const kept = []
  for (const t of next) {
    if (taskCost(t) > left) break
    left -= taskCost(t)
    kept.push(t)
  }
  if (kept.length && kept.length < next.length) log(`budget: picked ${kept.length} of ${next.length} tasks (${stats.units_spent} of ${BUDGET} units spent)`)
  if (!kept.length) log(`budget: ${stats.units_spent} of ${BUDGET} units spent; the next round does not fit`)
  return kept
}

async function checkpoint(why, ph, given) {
  const now = given || await takePrint('print', ph, false)
  if (!now) return null
  const changes = externalCode(diffPrints(lastPrint, now, kinds, IGNORE), ownFiles)
  ownFiles = []
  if (!needsReplan(changes)) { lastPrint = now; replanRun = 0; return null }
  if (MAX_REPLANS && stats.replans >= MAX_REPLANS) { log(`replan limit ${MAX_REPLANS} reached: ${why}`); return { status: `waiting for owner: replan limit ${MAX_REPLANS}`, stats } }
  if (REPLAN_STREAK && replanRun >= REPLAN_STREAK) { log(`${replanRun} replans in a row: the code keeps changing`); return { status: 'waiting for owner: code keeps changing', stats } }
  replanRun++
  const stop = await replan(why, changes, now)
  lastPrint = await takePrint('print', 'Plan', true)
  return stop
}

const info = await run('orchestrator', `Read the profile. Return its audience as one line, its log command ("" if the section is empty), and the paths listed under Product sources and Design sources. Edit no file.`, PROFILE_INFO, 'orchestrator:profile', 'Plan')
if (!info) return { status: 'error', message: `could not read the profile: ${PROFILE}`, stats }
audience = info.audience || ''
logCommand = info.log_command || ''
kinds = { requirements: [TASKS, ...sourcePaths(info.product_sources)], design: [PROFILE, ...sourcePaths(info.design_sources)] }

phase('Plan')
const first = await takePrint('print', 'Plan', false)
const saved = first && first.saved
version = saved ? saved.version : 0
if (!SKIP_PLAN) {
  const decisions = await planTasks(
    `Validate the initial task list in ${TASKS}. For each task: keep, cut, split, or add a missing task. Check that each task lists all its acceptance criteria; give the missing ones.`,
    `Read ${TASKS} and the PM decisions below. For each open task, write the spec (files, requirement IDs, entry point), the full acceptance criteria and the reads list. ${READS_ASK} Name each decision or hard rule that you checked.`, 'validate')
  await shell(writeCommand(RUNNER, CHANGES, planEntry(version, 'full plan of the task file', { requirements: [TASKS], design: [], code: [] }, decisions), true), 'write', 'Plan')
  lastPrint = await takePrint('print', 'Plan', true)
} else {
  lastPrint = saved ? saved.print : null
  if (saved && saved.pending) {
    pending = saved.pending
    const s = await replanStop()
    if (s) return s
  }
  const s = await checkpoint('since the last run', 'Plan', first)
  if (s) return s
  if (!lastPrint) lastPrint = await takePrint('print', 'Plan', true)
}

const planStop = await atStop('after the plan')
if (planStop) return planStop

let results = []
let accepted = []
let status = 'stopped'
for (let round = 0; round < MAX_ROUNDS; round++) {
  stats.rounds++
  if (round > 0) {
    const s = await checkpoint('during the run', 'Build')
    if (s) return s
  }
  phase('Build')
  const o = await run('orchestrator',
    `Update ${TASKS} and pick the next tasks.\n` +
    `Results of the last round: ${JSON.stringify(results.map(r => ({ id: r.id, done: r.done, blocked: r.blocked || null, stale: r.stale || null })))}\n` +
    `Blocked ids (the script wrote them to ${BLOCKED}; never pick one): ${JSON.stringify([...blockedIds])}\n` +
    `Accepted follow-ups (add each as a new task): ${JSON.stringify(accepted)}\n` +
    'Steps: remove each done task; remove each blocked task, because it is in ' + BLOCKED + '; keep a stale task open, because its source changed and the plan was updated; a qa task whose check failed waits on its fix tasks, so keep it open and do not pick it until they are done; add the accepted follow-ups with a new id each, never a blocked id; pick at most one ready task per lane of the profile, with its reads list from the task file. A task is ready when each task it waits on is done. A task that waits on a blocked task is not ready: name it in blocked_on_owner. open_count counts every open task. Set finished: true only when the task file holds no open task. ' +
    'Return closed_phases: each phase that had tasks before this update and has none now. If a ready task waits on an owner step, say so in blocked_on_owner.',
    ORCH, 'orchestrator', 'Build')
  accepted = []
  if (!o) { status = 'orchestrator failed'; break }
  const picked = (o.next || []).filter(t => !blockedIds.has(t.id))
  if (picked.length < (o.next || []).length) log(`dropped ${o.next.length - picked.length} picks of blocked tasks`)
  lastPrint = (await takePrint('print', 'Build', true)) || lastPrint
  const next = fitBudget(picked, (o.closed_phases || []).length > 0)
  if (picked.length && !next.length) { status = 'budget spent'; break }
  let reviewFollow = []
  const toReview = (o.closed_phases || []).filter(ph => (phaseReviews.get(ph) || 0) < MAX_PHASE_REVIEWS)
  ;(o.closed_phases || []).filter(ph => !toReview.includes(ph)).forEach(ph => log(`phase ${ph} was reviewed ${MAX_PHASE_REVIEWS} times; review skipped`))
  toReview.forEach(ph => phaseReviews.set(ph, (phaseReviews.get(ph) || 0) + 1))
  if (toReview.length) {
    const done = results.filter(r => r.done).map(r => `${r.id}: ${r.summary}`).join('\n') || '(see the log)'
    const ask = `Review the closed phase(s) ${toReview.join(', ')}. Done tasks of the last round:\n${done}`
    const reviews = await parallel([
      () => run('product-manager', `${ask}\nCheck product fit for the audience of the profile, and that each AC was met.`, REVIEW, 'pm:review', 'Review'),
      () => run('engineering-manager', `${ask}\nCheck design drift against the design sources and the hard rules of the profile.`, REVIEW, 'em:review', 'Review'),
      () => run('compliance-officer', `${ask}\nCheck the regulations that the project declares and the red lines of the profile. Give each broken line as a follow-up with its fix as the AC.`, REVIEW, 'compliance:review', 'Review'),
      () => run('privacy-officer', `${ask}\nTest each red line of the profile with its proof command. Give each broken line as a follow-up with its fix as the AC.`, REVIEW, 'privacy:review', 'Review'),
      () => run('reviewer', `${ask}\nReview the diff of the phase. Give each defect as a follow-up with its fix as the AC.`, REVIEW, 'reviewer:review', 'Review'),
    ])
    reviewFollow = reviews.flatMap(r => (r && r.follow_ups) || [])
  }
  const isFinished = o.finished || (o.open_count === 0 && !next.length)
  if (isFinished || !next.length) {
    const d = reviewFollow.length ? await triage(reviewFollow, 'follow-ups from the phase reviews') : []
    accepted = d.filter(x => x.action === 'add' || x.action === 'split')
    stats.followups_added += accepted.length
    if (accepted.length) { results = []; log(`review added ${accepted.length} follow-ups; loop goes on`); continue }
    status = isFinished ? 'finished' : o.blocked_on_owner ? `blocked on owner: ${o.blocked_on_owner}` : 'stalled: no ready task'
    break
  }
  results = (await parallel(next.map(t => () => runTask(t)))).filter(Boolean)
  results.filter(r => r.done).forEach(r => doneIds.add(r.id))
  ownFiles = results.flatMap(r => r.files)
  let follow = results.flatMap(r => r.follow_ups).concat(reviewFollow)
  const blocked = results.filter(r => r.blocked)
  blocked.forEach(b => { blockedIds.add(b.id); log(`${b.id}: blocked; moved to ${BLOCKED}`) })
  if (blocked.length) await shell(writeCommand(RUNNER, BLOCKED, blocked.flatMap(blockedLines), true), 'write', 'Build')
  if (blocked.length) follow = follow.concat(blocked.map(b => ({ title: `Blocked after ${b.failedChecks} failed QA checks: task ${b.id} ${b.title}`, lane: b.lane, from: 'blocked', reason: `It is in ${BLOCKED} and out of the task file. Split it into smaller tasks or add a changed task, each with a new id, or cut it by the cut order of the profile`, ac: [] })))
  const decisions = await triage(follow, 'follow-ups from the builders, QA and the reviews')
  accepted = decisions.filter(d => d.action === 'add' || d.action === 'split')
  stats.followups_added += accepted.length
  log(`round ${round + 1}: ${results.filter(r => r.done).length} done, ${blocked.length} blocked, ${results.filter(r => r.stale).length} stale, ${accepted.length} follow-ups accepted`)
}

const closeStop = await atStop('before the close')
if (closeStop) return closeStop

phase('Finish')
return { status, stats }
