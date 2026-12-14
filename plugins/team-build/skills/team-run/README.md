---
description: "The guide to the team-run skill of team-build."
tags: [readme, team-build, skills]
timestamp: 2026-12-13T20:57:59Z
---

# team-run

Works a task file until no task is open.

## What it does

Team mode is the default: the delivery team works the tasks. Set `mode = "solo"` in the `[team]` table of `devkit.toml` to opt out. In solo mode the model builds the tasks in order and runs the gate. The package `devkit_tasks` picks the next task, finds a change, runs the acceptance commands, counts the fix rounds, marks a task done and writes `BLOCKED.md`. The role team runs on request or with `mode = "role"`. For the teams, a workflow script hands the tasks to the agents and reads pass or fail from exit codes.

## Commands

```bash
uv run python -m devkit_tasks next
uv run python -m devkit_tasks changed --save
uv run python -m devkit_tasks check <id>
uv run python -m devkit_tasks done <id>
uv run python -m devkit_tasks block <id> --reason "<why>"
node --test plugins/team-build/workflows/
```

Each command takes `--tasks <file>` (default `TASKS.md`), `--root <folder>`, `--state <file>` (default `out/tasks-state.json`) and `--timeout <seconds>` (default 600). Exit 0 is a pass, 1 is a refusal or a failed check, 2 is bad input and 3 means no task is open.

## Code

| Module | Test |
|---|---|
| `src/devkit_tasks/tasks.py` | `src/devkit_tasks/test_tasks.py` |
| `src/devkit_tasks/blocked.py` | `src/devkit_tasks/test_blocked.py` |
| `src/devkit_tasks/fingerprint.py` | `src/devkit_tasks/test_fingerprint.py` |
| `src/devkit_tasks/state.py` | `src/devkit_tasks/test_state.py` |
| `src/devkit_tasks/runners.py` | `src/devkit_tasks/test_runners.py` |
| `src/devkit_tasks/commands.py` | `src/devkit_tasks/test_commands.py` |
| `src/devkit_tasks/cli.py` | `src/devkit_tasks/test_cli.py` |
| `src/devkit_tasks/__main__.py` | `src/devkit_tasks/test_main.py` |
| `../house-rules/src/devkit_lints/lint_code.py` | `../house-rules/src/devkit_lints/test_lint_code.py` |
| `../house-rules/src/devkit_lints/lint_structure.py` | `../house-rules/src/devkit_lints/test_lint_structure.py` |

## Evals

- `team-run-trigger`
- `role-team-trigger`
- `replan-trigger`
- `team-run-behaviour`
- `team-run-no-trigger`

## References and examples

- [references/PROFILE.md](references/PROFILE.md) is the profile template of the role team.
- [examples/task-file.md](examples/task-file.md) shows a task file and a blocked task.
- [examples/solo-run.md](examples/solo-run.md) shows the real output of `next`, `check` and `done`. `src/devkit_tasks/test_skill_examples.py` compares it with the commands.

## Limits

- Solo mode keeps its state in `out/tasks-state.json`.
- The commands read only the tables of the task file that have the columns `id`, `title`, `acceptance commands` and `status`. A status other than `open` or `done` is bad input.
- `check` shows only the last 5 lines of the output of a failed command. Run the command again to read all of its output.
- An acceptance command is a code span between `;` marks in the `acceptance commands` cell. A code span inside prose is not a command.
- `--root` can be a subfolder of the repository. The change print still covers the full repository.
- The model still builds the task, reads the diff of a change and writes `PLAN-CHANGES.md`.
- The 2 lints in the table come from the `house-rules` plugin.
- The workflow scripts are JavaScript, in the folder `workflows`, with tests next to them. They do not use `devkit_tasks`.
