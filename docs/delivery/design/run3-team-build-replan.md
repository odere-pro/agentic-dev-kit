---
description: "Design card: the role team finds a change of the code or the requirements."
tags: [design, docs]
timestamp: 2026-12-12T00:56:50Z
---

# Design card: run 3, team-build replan

Bottom line: the role team finds a change of the code or the requirements. Then it pauses, replans the affected tasks and tells each agent the new plan version. Stream folder: `plugins/team-build`.

## Requirements

| ID | Must |
|---|---|
| TB-23 | `workflows/drift.mjs` writes a git print command and reads its output. A change of the task file or a product source is a requirement change. A change of the profile or a design source is a design change. Other changed files are code changes. The state files do not count. Each path in the command is quoted |
| TB-24 | Files that the builders of the round return do not cause a replan |
| TB-25 | A replan is large when a decision cuts a task, a decision changes a done task, or a decision sets `red_line: true` |
| TB-26 | `team-build.js` holds the same drift code as `drift.mjs`, with no import |
| TB-27 | A resumed run compares the saved print with the current print. On a change, the PM and the EM replan before the first pick. The plan version goes up. `PLAN-CHANGES.md` gets one entry with the why, the paths and the decisions |
| TB-28 | Before each build round, a change pauses the next pick until the replan is done. A source change before a fix round makes the task stale, not blocked. Each agent prompt holds the plan version and points to `PLAN-CHANGES.md` |
| TB-29 | A third stop "after a replan". A large replan ends the run with "waiting for owner: after a replan". One approval with a named person passes one replan stop |
| TB-30 | Solo mode looks for a change before each task. The orchestrator, PM, EM, developer, document author and QA cards say how to act on a plan change. Eval case `replan-trigger` |

## Decisions

- The workflow script has no file access. Thus the orchestrator runs the git command that code writes, and returns its stdout unchanged. Code compares the prints.
- A workflow cannot stop an agent while it runs. The run checks at its start, before each build round and before each fix round.
- The run applies the plan to the task file before the stop "after the plan". A resumed run does not run the full plan again. It replans only when it finds a change.
- The eval graders count the Agent tool, which is the current name of the Task tool. The `team-run` description tells the model to load it first, and each workflow says to start it only from `team-run`.
- `team-build.js` holds more than 300 lines, because a workflow script cannot import `stop.mjs` or `drift.mjs`.

## Acceptance

- `node --test plugins/team-build/workflows/`
- `uv run pytest plugins/team-build -q`
- `make check`
- `make eval-plugin PLUGIN=team-build TAG=trigger MODEL=sonnet`
