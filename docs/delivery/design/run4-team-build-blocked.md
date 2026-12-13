# Design card: run 4, team-build blocked tasks

Bottom line: the role team moves a blocked task out of the task file and never builds it again. A lost agent result blocks the task. The run does not drop it. Stream folder: `plugins/team-build`.

## Requirements

| ID | Must |
|---|---|
| TB-32 | After 2 QA send-backs, the script appends the task and its failures to `BLOCKED.md` next to the task file. Code drops each pick of a blocked id. The orchestrator removes the task from the task file. A task that waits on a blocked task is not ready and goes to `blocked_on_owner`. The product manager (PM) triages the blocked task: split, add with a new id, or cut |
| TB-33 | When a builder or QA returns no result, the task is blocked with the failure "agent result". It gets the same steps as TB-32 |

## Decisions

- Code writes `BLOCKED.md`, because the run must not depend on the orchestrator for this step. `BLOCKED.md` is a state file. A change to it does not cause a replan.
- A task that the product manager cuts needs no change to the task file, because the task is already out of it.
- A task with no builder (lane `qa`) is blocked only when QA returns no result. A failed QA check of such a task still gives follow-ups.

## Acceptance

- `node --test plugins/team-build/workflows/`
- `make check`
