export const STOPS = Object.freeze(['after the plan', 'before the close', 'after a replan'])

const named = value => typeof value === 'string' && value.trim().length > 0

export function acceptedApproval(stop, approvals) {
  const list = Array.isArray(approvals) ? approvals : []
  return list.find(a => a && a.stop === stop && named(a.person)) || null
}

export function stopDecision(stop, approvals) {
  const approval = acceptedApproval(stop, approvals)
  if (approval) return { proceed: true, status: 'continue', approval }
  return { proceed: false, status: `waiting for owner: ${stop}`, approval: null }
}

export async function passStop(stop, approvals, worklogAdd) {
  const decision = stopDecision(stop, approvals)
  if (decision.proceed) await worklogAdd(decision.approval)
  return decision
}
