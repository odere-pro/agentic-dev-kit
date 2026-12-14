---
description: "Hooks of team-build: one Bash guard for the agents of the plugin."
tags: [agents, scripts]
timestamp: 2026-12-14T10:20:28Z
---

# scripts

**Bottom line:** One PreToolUse hook lets seven team agents: collector, developer, document-author, orchestrator, privacy-officer, qa and worker run only Python, `make` and git reads.

## Why

Hard rule 8 says that plugin work runs as Python, with no shell. An agent file can name only the bare `Bash` tool, so a hook limits the commands.

## How

| File | What it holds |
|---|---|
| `team_bash_guard.py` | PreToolUse on Bash. `RESTRICTED_AGENTS` lists the agents. For such an agent, the hook denies a command that is not `python3`, `PYTHONPATH=<path> python3`, `uv run python`, `make` or `git status`, `diff`, `log` or `show`, and a command with shell syntax. Other agents and the main session pass. It blocks when it fails. `make lint-imports` reads `RESTRICTED_AGENTS` |
| `hook_io.py` | A byte-equal copy of the shared hook edge from `house-rules`, with `guard_bash` and `bash_form_problem` |
| `conftest.py` | Puts this folder on the import path of the tests |

- **Tests:** `*_test.py` files next to the hook.
