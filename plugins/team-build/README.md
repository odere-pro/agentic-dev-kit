---
description: "The guide to the plugin team-build: two teams and a skill that runs the delivery team by default."
tags: [readme, team-build]
timestamp: 2026-12-08T05:25:40Z
---

# team-build

Bottom line: team-build gives 2 teams and a skill that runs the delivery team by default. The delivery team has 4 agents. The role team has 6 agents.

## Use it

1. Write your tasks in `TASKS.md`, one row for each task. A task is done when each of its acceptance commands passes:

   ```text
   | id | title | files | acceptance commands | status |
   |---|---|---|---|---|
   | T1 | Show the new type in the report | `app/cli.py` | `uv run pytest -k report` | open |
   ```

2. Start the team. Write this in Claude Code, or ask Claude to deliver the tasks:

   ```text
   /team-build:team-run
   ```

3. Wait for the delivery team. Its 4 agents plan each task, build it test first and check the exit codes. The team pushes nothing by default.
4. Read `BLOCKED.md`. A task goes there when it still fails after 2 fix rounds, and it needs your decision.
5. To work without a team, set `mode = "solo"` in the `[team]` table of `devkit.toml`. One session then does the tasks in order.

## What it holds

| Part | Model | Job |
|---|---|---|
| `orchestrator` agent | sonnet | Picks the next task, writes its card, reads exit codes |
| `designer` agent | opus | Writes the design card for a phase |
| `worker` agent | sonnet | Builds one task, test first |
| `collector` agent | haiku | Reports results. It has no Write or Edit tool |
| `product-manager` agent | opus | Triages tasks and follow-ups. Read-only |
| `engineering-manager` agent | opus | Writes specs and checks design drift. Read-only |
| `developer` agent | sonnet | Builds a code task, test first |
| `document-author` agent | sonnet | Writes docs in Simplified Technical English |
| `qa` agent | haiku | Checks each acceptance criterion. Read-only |
| `privacy-officer` agent | opus | Tests the red lines of the profile. Read-only |
| `team-run` skill | session model | Works the task file until no task is open |

## Modes

- A deliver request runs with devkit. The default mode is team. Set `mode` in the `[team]` table of `devkit.toml` to change the default for each deliver request. The words of the owner override the setting.

  | `mode` | Default for a deliver request |
  |---|---|
  | `solo` | Opt out of the team agents. One session works the tasks |
  | `team` | The delivery team. This is the value when the key is not there |
  | `role` | Opt in to the role team. It still needs a profile path |

  `uv run python -m devkit_tasks mode` prints the mode and where it comes from. A bad value or an unknown key exits 2.
- Solo mode runs on request or with `mode = "solo"`. One session works the tasks in order, then runs the gate. The package `devkit_tasks` keeps the state: next task, change since the last check, acceptance check, done and `BLOCKED.md`. Run `uv run python -m devkit_tasks --help`.
- Team mode runs the delivery team with `workflows/deliver.js`. It is the default. It also runs on request.
- Role team runs the role team with `workflows/team-build.js`. It runs on request or with `mode = "role"`, and needs a profile path.

## Workflow files

The plugin holds 3 workflow files in `workflows/`.

| File | Job |
|---|---|
| `deliver.js` | Delivers each phase in 4 steps: design, implement, verify, push |
| `team-build.js` | Runs the role team. Args `tasks` and `profile` are required |
| `stop.mjs` | Holds the 3 owner stops. `team-build.js` holds the same code inline |
| `drift.mjs` | Finds a change and decides a replan. `team-build.js` holds the same code inline |

The agents of this plugin run no shell. A PreToolUse hook in `scripts/` lets them run only Python, `make` and git reads, so the workflows run each project command as `python3 -m devkit_tasks run '<command>'`.

`plugin.json` lists `deliver.js` and `team-build.js` in its `workflows` key. Claude Code loads them by name. If your Claude Code version does not load plugin workflows, give the Workflow tool the script path, for example `plugins/team-build/workflows/team-build.js`. Helpers and tests use `.mjs` and do not load as workflows.

## Skills of other plugins

`worker`, `developer` and `document-author` can load a skill of each installed plugin. The code builders look for a skill that fits before they write. A rule of the project or of the task card wins over a skill.

## Context

The agents use the content tools of the plugin `house-rules` (`python3 -m devkit_context`).

- The writer of a task card fills its `reads` list from `devkit_context for`, with the paths of the task and its requirement ID. In team mode the `designer` writes the card. In the role team the `engineering-manager` writes the spec.
- Each builder reads the `reads` list first. It runs `find` for more, and never reads a full folder of documents.
- Each answer gives `pack_reads`, `extra_reads` and `stale_cited`. The run gives `needed_read_share`: `pack_reads` divided by all reads.
- `qa` runs `validate` on each changed document and `check` on the tree.
- The `designer`, the `engineering-manager` and the `product-manager` can run only the read commands `find`, `for`, `validate`, `tags` and `check`. The hook in `scripts/` denies each other command.
- Pass `contextRoot` with the folder of `house-rules` when the project has no `devkit_context` on its Python path.

## Shared agents

The role team calls 3 agents from other plugins. Install the plugins first.

- `reg-check:compliance-officer` checks the declared regulations.
- `house-rules:reviewer` reviews a diff.
- `house-rules:tester` writes outcome tests.

## Profile

Each role agent reads the project `PROFILE.md` first and holds no project word. Copy the template `skills/team-run/references/PROFILE.md` and fill it.

## Owner stops

The role team has 3 stops: "after the plan", "before the close" and "after a replan". A named person in `args.approvals` passes a stop. Without one, the run ends with "waiting for owner: <stop>". A passed stop runs the log command of the profile. An empty log command skips the step.

## Change and replan

The code or the requirements can change after the last run or during a run. The role team finds the change, pauses, replans and tells each agent.

1. The orchestrator runs a git command that the workflow writes. It prints the commit, a hash of each changed file and a hash of each source. Code compares 2 prints. Prose never decides a change.
2. A change of the task file or a product source is a requirement change. A change of the profile or a design source is a design change. Other changed files are code changes. Files that the team wrote in the round do not count.
3. The run checks at its start, before each build round and before each fix round of a task. A workflow cannot stop a running agent, so a check happens only at these points.
4. On a change, the run picks no new task. The product manager (PM) triages the affected tasks and the engineering manager (EM) respecs them. The orchestrator applies the plan, writes an entry to `PLAN-CHANGES.md` and raises the plan version. A task whose source changed before a fix round becomes stale, not blocked.
5. Each agent prompt holds the plan version. A builder reads the entry of a newer version first.
6. A large replan waits for the owner: it cuts a task, it changes a done task, or it touches a red line.
7. The run keeps its state in `.team-run/plan-state.txt` next to the task file. Set `args.state` to use another path.

## Rules

- A task card holds 40 lines or less and names paths, not content.
- An agent returns JSON of 30 lines or less. Long output goes to a file.
- A task gets at most 2 fix rounds. Then it goes to `BLOCKED.md` and the run goes on.
- In the role team, the script writes a blocked task to `BLOCKED.md` next to the task file and never sends it to a builder again. A task that waits on it ends the run with "blocked on owner". The PM triages the blocked task: split it, add a changed task with a new id, or cut it.
- An agent that returns no result blocks its task. The run does not drop the task.
- A task in lane `qa` that fails its check gives fix tasks and waits on them. Its third failed check blocks it.
- Code drops a follow-up that repeats an earlier one with other words. Each phase gets 2 reviews at most in one run.

## Limits

The role team has 3 optional limits. Without them, the run has no limit other than `maxRounds` (30).

| Arg | Effect |
|---|---|
| `budget` | `low`, `medium`, `large` or a number of units. An agent call costs 1 (haiku), 3 (sonnet) or 5 (opus). The run builds fewer tasks at a time, then stops with "budget spent" |
| `maxReplans` | The run stops for the owner before one more replan |
| `replanStreak` | The run stops for the owner when the code changed before this number of rounds in a row |

| Preset | Budget | `maxReplans` | `replanStreak` | Fits |
|---|---|---|---|---|
| `low` | 400 | 2 | 2 | 10 tasks or less |
| `medium` | 1000 | 4 | 2 | 25 tasks or less |
| `large` | 2000 | 6 | 3 | 40 tasks or less |

The design card `docs/delivery/design/run4-team-build-blocked.md` gives the simulation behind these values. Each limit counts one run. A resumed run starts again from 0.
- Code decides pass or fail from exit codes.
- The owner decides only a failed push, a licence change, a red-line conflict or a large replan.
