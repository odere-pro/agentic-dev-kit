---
description: "Design card: the role team moves a blocked task out of the task file and never builds it again."
tags: [design, docs]
timestamp: 2026-12-13T20:19:08Z
---

# Design card: run 4, team-build blocked tasks

Bottom line: the role team moves a blocked task out of the task file and never builds it again. A lost agent result blocks the task. The run does not drop it. A reworded copy of a follow-up does not get to triage again, and each phase gets 2 reviews at most. Stream folder: `plugins/team-build`.

## Requirements

| ID | Must |
|---|---|
| TB-32 | After 2 QA send-backs, the script appends the task and its failures to `BLOCKED.md` next to the task file. Code drops each pick of a blocked id. The orchestrator removes the task from the task file. A task that waits on a blocked task is not ready and goes to `blocked_on_owner`. The product manager (PM) triages the blocked task: split, add with a new id, or cut |
| TB-33 | When a builder or QA returns no result, the task is blocked with the failure "agent result". It gets the same steps as TB-32 |
| TB-34 | A failed check of a task in lane `qa` gives a fix follow-up for each failure, and the task waits on those fixes. The third failed check of the same task in one run blocks it, with the same steps as TB-32 |
| TB-35 | Code drops a follow-up before triage when its words overlap an earlier follow-up by 60% or more. The words come from the title and the acceptance criteria, with short words and common words removed. The earlier follow-up can come from this batch or from a decision of the run. A follow-up of a blocked task is never dropped |
| TB-36 | Each phase gets 2 reviews at most in one run. When a phase closes again after that, the run logs it and skips the review |
| TB-37 | Optional `maxReplans` and `replanStreak`. When one more replan would go over `maxReplans`, the run ends with "waiting for owner: replan limit N". When the code changed before each of `replanStreak` rounds in a row, the run ends with "waiting for owner: code keeps changing". Without them, the run replans as before |
| TB-38 | Optional `budget`: a preset name or a number of units. Each agent call costs units by its model: haiku 1, sonnet 3, opus 5. After each pick, code estimates the worst cost of the round. It keeps the picks that fit and stops with "budget spent" when none fits. The stats give `units_spent` and `budget` |

## Decisions

- Code writes `BLOCKED.md`, because the run must not depend on the orchestrator for this step. `BLOCKED.md` is a state file. A change to it does not cause a replan.
- A task that the product manager cuts needs no change to the task file, because the task is already out of it.
- A task in lane `qa` has no builder, so it has no send-backs. Code counts its failed checks for each task id across rounds. A limit of 3 matches a code task: 1 check and 2 checks again.

- The run keeps each follow-up that the product manager decided, also a cut one. A reviewer cannot raise a cut item again with new words.
- The overlap check needs 3 words or more on each side. A shorter follow-up is dropped only when its title is the same.
- Without the review limit, a review can add a follow-up to a phase, the phase closes again, and the next review adds a new follow-up. The limit ends this loop.

## Limits

All limits are optional. Without them, the run is the same as before. A preset sets all 3 limits. An explicit `maxReplans` or `replanStreak` replaces the value of the preset.

| Preset | `budget` (units) | `maxReplans` | `replanStreak` | Fits |
|---|---|---|---|---|
| `low` | 400 | 2 | 2 | A slice of 10 tasks or less |
| `medium` | 1000 | 4 | 2 | A feature of 25 tasks or less |
| `large` | 2000 | 6 | 3 | A release of 40 tasks or less |

The values come from a simulation of the script with fake agents. The simulation used 2 lanes, phases of 5 tasks, and a first QA pass rate of 60% or 90%. It had no follow-ups and no handovers. Thus each preset has 2 times the units that the simulation used:

| Tasks | Units at 90% pass | Units at 60% pass |
|---|---|---|
| 5 | 108 | 122 |
| 10 | 171 | 199 |
| 15 | 243 | 285 |
| 25 | 378 | 470 |
| 40 | 590 | 724 |

- A unit is a weight, not a token count. The weights follow the price order of the models. Change them in `WEIGHT` when the prices change.
- The budget counts one run. A run that you start again with `resumed: true` gets a new budget.
- The check is between rounds. A task is never stopped in the middle. The open tasks stay in the task file.
- The estimate of a round has no handovers. Thus a run can go a little over its budget.
- More than about 60 tasks do not fit in 30 rounds with 2 lanes. Thus a budget above `large` helps only with `maxRounds`.

## Acceptance

- `node --test plugins/team-build/workflows/`
- `make check`
