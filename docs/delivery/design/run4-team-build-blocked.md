# Design card: run 4, team-build blocked tasks

Bottom line: the role team moves a blocked task out of the task file and never builds it again. A lost agent result blocks the task. The run does not drop it. Stream folder: `plugins/team-build`.

## Requirements

| ID | Must |
|---|---|
| TB-32 | After 2 QA send-backs, the script appends the task and its failures to `BLOCKED.md` next to the task file. Code drops each pick of a blocked id. The orchestrator removes the task from the task file. A task that waits on a blocked task is not ready and goes to `blocked_on_owner`. The product manager (PM) triages the blocked task: split, add with a new id, or cut |
| TB-33 | When a builder or QA returns no result, the task is blocked with the failure "agent result". It gets the same steps as TB-32 |
| TB-34 | A failed check of a task in lane `qa` gives a fix follow-up for each failure, and the task waits on those fixes. The third failed check of the same task in one run blocks it, with the same steps as TB-32 |

## Decisions

- Code writes `BLOCKED.md`, because the run must not depend on the orchestrator for this step. `BLOCKED.md` is a state file. A change to it does not cause a replan.
- A task that the product manager cuts needs no change to the task file, because the task is already out of it.
- A task in lane `qa` has no builder, so it has no send-backs. Code counts its failed checks for each task id across rounds. A limit of 3 matches a code task: 1 check and 2 checks again.

## Acceptance

- `node --test plugins/team-build/workflows/`
- `make check`
