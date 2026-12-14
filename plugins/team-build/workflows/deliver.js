export const meta = {
  name: 'deliver',
  description: 'Deliver each phase in 4 steps: design, implement, verify, push',
  whenToUse: 'Start it only from the team-run skill, in team mode on request.',
  phases: [
    { title: 'Design', detail: 'designer writes the card' },
    { title: 'Implement', detail: 'worker builds the task' },
    { title: 'Verify', detail: 'collector runs acceptance commands' },
    { title: 'Push', detail: 'scans, one commit, guarded push' },
  ],
}

export const PHASE_STEPS = ['design', 'implement', 'verify', 'push']
export const MAX_FIX_ROUNDS = 2
export const MAX_CARD_LINES = 40
export const SCAN_COUNT = 3

const shq = s => `'${String(s).replace(/'/g, `'\\''`)}'`
export function tasksRunner(pluginRoot) {
  return typeof pluginRoot === 'string' && pluginRoot.trim() ? `PYTHONPATH=${shq(pluginRoot.trim().replace(/\/+$/, '') + '/src')} python3 -m devkit_tasks` : 'python3 -m devkit_tasks'
}
let taskCommands = tasksRunner('')
const withCommands = text => `${text} Task commands: ${taskCommands}. Run each project command as "${taskCommands} run '<command>'".`

export function verdict(exitCodes) {
  if (!Array.isArray(exitCodes) || exitCodes.length === 0) return 'fail'
  return exitCodes.every((code) => code === 0) ? 'pass' : 'fail'
}

export function followUpAllowed(exitCodes) {
  if (!Array.isArray(exitCodes)) return false
  return exitCodes.some((code) => Number.isInteger(code) && code !== 0)
}

export function nextRound(task) {
  const round = task.round ?? 0
  if (verdict(task.exitCodes) === 'pass') return { action: 'done', round }
  if (round < MAX_FIX_ROUNDS) return { action: 'fix', round: round + 1 }
  return { action: 'blocked', round }
}

export function cardFits(text) {
  return String(text).split('\n').length <= MAX_CARD_LINES
}

export function blockedEntry(task) {
  const codes = (task.exitCodes ?? []).join(', ')
  return `- ${task.id}: blocked after ${MAX_FIX_ROUNDS} fix rounds. Exit codes: ${codes}.`
}

export function pushDecision({ push, remote, scanCodes }) {
  if (push !== true) return { allowed: false, ownerAsk: false, reason: 'push is not enabled' }
  if (!remote) return { allowed: false, ownerAsk: false, reason: 'no remote set' }
  const scansClean = Array.isArray(scanCodes) && scanCodes.length === SCAN_COUNT && verdict(scanCodes) === 'pass'
  if (!scansClean) return { allowed: false, ownerAsk: true, reason: 'a scan failed or did not run' }
  return { allowed: true, ownerAsk: false, reason: 'clean' }
}

const CODES_SCHEMA = {
  type: 'object',
  properties: {
    exitCodes: { type: 'array', items: { type: 'integer' } },
    note: { type: 'string' },
  },
  required: ['exitCodes'],
}

const CARD_SCHEMA = {
  type: 'object',
  properties: { card: { type: 'string' }, path: { type: 'string' } },
  required: ['path'],
}

async function runTask(task, config) {
  const design = await agent(
    `Write the design card for ${task.id} at ${task.card}. Keep it to ${MAX_CARD_LINES} lines. Return its path.`,
    { phase: 'Design', agentType: 'designer', schema: CARD_SCHEMA, label: `design ${task.id}` },
  )
  const card = design?.path ?? task.card
  await agent(withCommands(`Build ${task.id} from ${card}. Tests first. Return nothing long.`), {
    phase: 'Implement', agentType: 'worker', label: `build ${task.id}`,
  })
  let state = { round: 0, exitCodes: [] }
  for (;;) {
    const run = await agent(
      withCommands(`Run each acceptance command of ${task.id} from ${card}. Return the exit codes in order.`),
      { phase: 'Verify', agentType: 'collector', schema: CODES_SCHEMA, label: `verify ${task.id} r${state.round}` },
    )
    state = { ...state, exitCodes: run?.exitCodes ?? [] }
    const step = nextRound(state)
    if (step.action !== 'fix') return { id: task.id, ...step, exitCodes: state.exitCodes }
    await agent(withCommands(`Fix the failed acceptance command of ${task.id} (fix round ${step.round}). Card: ${card}.`), {
      phase: 'Implement', agentType: 'worker', label: `fix ${task.id} r${step.round}`,
    })
    state = { ...state, round: step.round }
  }
}

async function pushPhase(phaseName, results, config) {
  const scan = await agent(
    withCommands('Run the secrets scan, the PII scan and the case-word lint. Return the three exit codes in that order.'),
    { phase: 'Push', agentType: 'collector', schema: CODES_SCHEMA, label: `scans ${phaseName}` },
  )
  const decision = pushDecision({ push: config.push, remote: config.remote, scanCodes: scan?.exitCodes })
  if (!decision.allowed) return { pushed: false, ...decision }
  await agent(
    withCommands(`Make one commit for phase ${phaseName} in the git user's name with no attribution line. Then push to ${config.remote}.`),
    { phase: 'Push', agentType: 'worker', label: `push ${phaseName}` },
  )
  return { pushed: true, ...decision }
}

async function main(config) {
  taskCommands = tasksRunner(config.pluginRoot)
  const out = []
  for (const phaseDef of config.phases ?? []) {
    log(`phase ${phaseDef.name}`)
    const results = []
    for (const task of phaseDef.tasks) results.push(await runTask(task, config))
    const blocked = results.filter((r) => r.action === 'blocked')
    if (blocked.length) {
      await agent(`Append these lines to BLOCKED.md:\n${blocked.map(blockedEntry).join('\n')}`, {
        phase: 'Verify', agentType: 'worker', label: `blocked ${phaseDef.name}`,
      })
    }
    const pushed = await pushPhase(phaseDef.name, results, config)
    out.push({ phase: phaseDef.name, results, pushed })
  }
  return out
}

export const result = typeof agent === 'function' ? await main(args ?? {}) : undefined
