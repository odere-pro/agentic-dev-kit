# team-build

Bottom line: team-build gives 2 teams and a skill that runs solo by default. The delivery team has 4 agents. The role team has 6 agents.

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

- Solo mode is the default. One session works the tasks in order, then runs the gate.
- Team mode runs the delivery team with `workflows/deliver.js`. It runs only on request.
- Role team runs the role team with `workflows/team-build.js`. It runs only on request and needs a profile path.

## Workflow files

The plugin holds 3 workflow files in `workflows/`.

| File | Job |
|---|---|
| `deliver.js` | Delivers each phase in 4 steps: design, implement, verify, push |
| `team-build.js` | Runs the role team. Args `tasks` and `profile` are required |
| `stop.mjs` | Holds the 2 owner stops. `team-build.js` holds the same code inline |

`plugin.json` lists `deliver.js` and `team-build.js` in its `workflows` key. Claude Code loads them by name. If your Claude Code version does not load plugin workflows, give the Workflow tool the script path, for example `plugins/team-build/workflows/team-build.js`. Helpers and tests use `.mjs` and do not load as workflows.

## Shared agents

The role team calls 3 agents from other plugins. Install the plugins first.

- `reg-check:compliance-officer` checks the declared regulations.
- `house-rules:reviewer` reviews a diff.
- `house-rules:tester` writes outcome tests.

## Profile

Each role agent reads the project `PROFILE.md` first and holds no project word. Copy the template `skills/team-run/references/PROFILE.md` and fill it.

## Owner stops

The role team has 2 stops: "after the plan" and "before the close". A named person in `args.approvals` passes a stop. Without one, the run ends with "waiting for owner: <stop>". A passed stop runs the log command of the profile. An empty log command skips the step.

## Rules

- A task card holds 40 lines or less and names paths, not content.
- An agent returns JSON of 30 lines or less. Long output goes to a file.
- A task gets at most 2 fix rounds. Then it goes to `BLOCKED.md` and the run goes on.
- Code decides pass or fail from exit codes.
- The owner decides only a failed push, a licence change or a red-line conflict.
