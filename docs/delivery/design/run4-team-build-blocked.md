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

## Decisions

- Code writes `BLOCKED.md`, because the run must not depend on the orchestrator for this step. `BLOCKED.md` is a state file. A change to it does not cause a replan.
- A task that the product manager cuts needs no change to the task file, because the task is already out of it.
- A task in lane `qa` has no builder, so it has no send-backs. Code counts its failed checks for each task id across rounds. A limit of 3 matches a code task: 1 check and 2 checks again.

- The run keeps each follow-up that the product manager decided, also a cut one. A reviewer cannot raise a cut item again with new words.
- The overlap check needs 3 words or more on each side. A shorter follow-up is dropped only when its title is the same.
- Without the review limit, a review can add a follow-up to a phase, the phase closes again, and the next review adds a new follow-up. The limit ends this loop.

## Acceptance

- `node --test plugins/team-build/workflows/`
- `make check`
