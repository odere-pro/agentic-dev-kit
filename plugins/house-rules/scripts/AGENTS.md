---
description: "Hooks of house-rules: session rules, fix after an edit and the check at Stop."
tags: [agents, scripts]
timestamp: 2026-12-12T12:00:00Z
---

# scripts

**Bottom line:** Six hooks. The session gets the house rules, and Stop gets one ruff check. An edit cannot change a front matter timestamp, and it gets a ruff fix. The first edit in a feature folder gets a pointer to its rules. The reviewer and the tester run only Python, `make` and git reads.

## Why

Claude Code runs these hooks with the plugin folder as the only import path. So each hook uses the standard library and its own plugin only. Each message names kinds and keys, never values.

## How

| File | What it holds |
|---|---|
| `session_rules.py` | SessionStart. Prints `rules/*.md` in name order as `additionalContext`, because a plugin cannot ship `.claude/rules`. Fails above the 10,000 character limit of hook context |
| `keep_timestamp.py` | PreToolUse on Write, Edit and MultiEdit. Denies a change to the `timestamp` line of the front matter of a Markdown file on disk, because the timestamp is the time of creation. A new file, a file without a block and an exempt file pass. The exempt list is `[frontmatter] exempt`, or the default list. It reads only the tool input, the file and `devkit.toml`, and runs no program. Fails open |
| `house_bash_guard.py` | PreToolUse on Bash. `RESTRICTED_AGENTS` holds `reviewer` and `tester`. For them it denies a command that is not `python3`, `PYTHONPATH=<path> python3`, `uv run python`, `make` or `git status`, `diff`, `log` or `show`, and a command with shell syntax. It blocks when it fails |
| `post_edit_fix.py` | PostToolUse on Write, Edit and MultiEdit. Fixes and formats the one Python file that Claude wrote. Off until `[hooks] python_fix = true`. Fails open |
| `stop_check.py` | Stop. Keeps Claude in the turn one time while ruff finds problems in the changed Python files. Off until `[hooks] stop_check = true`. Fails open. Runs no tests |
| `folder_pointer.py` | PreToolUse on Write, Edit and MultiEdit. On the first edit in a feature folder in a session, it adds one line of context: the path of the folder `AGENTS.md` and its description. Off until `[context]` exists. A file in the temporary folder keeps the folders of each session. Fails open |
| `hook_settings.py` | The `[hooks]` table: `python_fix`, `stop_check` and `fix_exclude` |
| `hook_io.py` | The source of the shared hook edge. `guard_bash` and `bash_form_problem` hold the Bash form rule of the agent guards. Each plugin that uses it keeps a byte-equal copy, and `hook_io_copies_test.py` checks the copies |
| `hook_cases.py`, `conftest.py` | Runs a hook as its own process in an empty folder with an empty PATH. Each case name is the spec line |

- **Ruff:** the hooks use ruff only from the project `.venv`. Git runs no program from the repo settings.
- **Tests:** `*_test.py` files next to the hooks.
