---
description: "Solo mode of team-run in code: task file, change print, acceptance check, done and blocked."
tags: [agents, devkit_tasks]
timestamp: 2026-12-13T12:00:00Z
---

# devkit_tasks

**Bottom line:** `devkit_tasks` does the bookkeeping of solo mode. It picks the next task, finds a change and runs the acceptance commands. It also counts fix rounds, marks a task done and writes `BLOCKED.md`. For the team workflows it takes the change print, writes plan files and runs project commands with no shell.

## Why

The model must not decide pass or fail, count rounds or edit the task table by hand. Code reads exit codes and rewrites the files the same way each time. The team workflows keep the same rules in JavaScript: 2 fix rounds, then `BLOCKED.md`.

## How

| File | What it holds |
|---|---|
| `tasks.py` | Reads each table with the columns `id`, `title`, `acceptance commands` and `status`. Other tables are skipped. A row with a wrong cell count, an empty or repeated id or a status other than `open` or `done` is bad input and names the row. `set_status` returns the new text of the file. The acceptance commands follow the rule below |
| `blocked.py` | Reads the ids in `BLOCKED.md` and writes the entry line of `deliver.js`: `- <id>: blocked after 2 fix rounds. Exit codes: <codes>.` plus the reason |
| `fingerprint.py` | The print of the work: HEAD, a hash of each dirty file with its status code, and a hash of the task file. It compares two prints and lists at most 20 paths. Paths come from `git status` and are relative to the top of the repository (`git rev-parse --show-toplevel`). The state file, `BLOCKED.md` and the task file are left out of the file list |
| `state.py` | The state file `out/tasks-state.json`: the saved print, the failed rounds of each task and the last check of each task with a hash of its row |
| `runners.py` | The real git and command runners. The command runner uses no shell. It splits a command with `shlex` and runs each part as an argument list. It keeps stdout and stderr together. It stops a command at the timeout (default 600 seconds) and gives exit code 124. A program that is not found gives exit code 127. A test injects fakes |
| `commands.py` | The five commands. Each returns an exit code and the lines to print |
| `drift.py` | The commands `print` and `write` of the team workflow. `print` gives the `HEAD`, `DIRTY`, `COMMITTED` and `FILE` lines and the saved state as `SAVED` lines. With `--save` it writes the state file. `write` writes or appends lines and makes the folder. Git runs as an argument list |
| `profile.py`, `tool_cli.py` | The commands `run`, `run-gate`, `run-proof` and `run-log`. `run` runs one project command and gives its exit code. The others take the gate command of a lane or a gate, the proof command of a red line, or the log command from the profile and run it with the runner. `run-log` adds its text as one last argument. A profile cell with no command is bad input and exits 2 |
| `mode.py` | The command `mode`. It reads the key `mode` of the `[team]` table in `devkit.toml` under `--root` and prints `mode: <value> (<source>)`. The values are `solo`, `team` and `role`. Without the file, the table or the key, the mode is `team`. A bad value, an unknown key or a file that does not parse is bad input and exits 2 |
| `cli.py` | Command `python -m devkit_tasks <command> [--tasks TASKS.md] [--root .] [--state out/tasks-state.json] [--timeout 600]`. Exit 0 pass, 1 refused or failed, 2 bad input, 3 no open task |
| `__main__.py` | Runs `cli.main` for `python -m devkit_tasks` |

- **Row hash:** a check stores a hash of the row without its status. `done` refuses when the row changed after the check.
- **Own writes:** `done` saves the full print after it marks the row. The edits of the task become the new baseline, so the next `changed` prints `changed: no` when nothing else changed.
- **Acceptance commands:** the cell is split at each `;` that is outside a code span. A part that is exactly one code span is a command. Any other part is prose and gives no command. Thus "`make test` passes in `src/`" gives no command, and `check` refuses the task as bad input.
- **Command form:** a command is one program with its arguments. A leading `NAME=value` sets an environment variable. Join commands only with `&&` or `;`. They run in order and stop at the first failure. A pipe, a redirect, `$(...)` or a backtick is refused before any command runs, and `check` exits 2.
- **Rounds:** a failed check adds 1 round. A passed check sets the count to 0. So `block` needs the last 2 checks to fail. At 2 rounds or more, `check` prints `round 2 of 2, block the task`.
- **Output:** on `FAIL`, `check` writes the last 5 lines of the output under each failed command line. It indents them by 4 spaces.
- **Run:** `uv run pytest plugins/team-build -q`.
- **Timeout:** all steps of one command share one deadline. `run_steps` reads its clock one time for the deadline and one time after each step starts. So the start of a program counts in the timeout.
- **Timeout tests:** do not put a short real timeout around a child that must print first. On a busy machine, the start of the interpreter can take longer than the timeout. Give `run_steps` a `clock` that waits for a signal from the child and then returns a time after the deadline.
- **Tests:** `test_*.py` next to the modules. No test calls the network. Two tests use a real git repository in a temporary folder. One of them sets `--root` to a subfolder.
