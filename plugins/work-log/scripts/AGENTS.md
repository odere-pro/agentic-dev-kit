---
description: "Hooks of work-log: activity events and the approval guard."
tags: [agents, scripts]
timestamp: 2026-12-12T12:00:00Z
---

# scripts

**Bottom line:** One Stop hook records activity, and one PreToolUse hook keeps agents away from approvals.

## Why

Claude Code runs these hooks with the plugin folder as the only import path. So each hook uses the standard library and its own plugin only. Each message names kinds and keys, never values.

## How

| File | What it holds |
|---|---|
| `activity.py` | Stop. Records one event without content: time, apps and changed files. It goes to `[worklog] activity`, an ignored file. It never blocks |
| `approval_guard.py` | PreToolUse on Write, Edit and MultiEdit. Blocks an agent edit of `approved_by` or `approved_on` in the acceptance file. Other fields pass |
| `hooklib.py` | The shared edge. The guard fails closed, but only one time in a row |

- **Old Python:** on Python older than 3.11, the guard blocks every edit with `python-too-old`, and `activity.py` writes that reason to stderr and exits 0. The version check comes before the imports, because the hooks need `tomllib`.
- **Tests:** `*_test.py` files run each hook as Claude Code does.
