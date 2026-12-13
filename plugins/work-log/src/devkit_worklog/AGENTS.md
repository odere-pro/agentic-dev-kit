---
description: "AI work log, requirement trace, acceptance status and approval of test intent."
tags: [agents, devkit_worklog]
timestamp: 2026-12-12T12:00:00Z
---

# devkit_worklog

**Bottom line:** The work log keeps one JSON line for each event. The trace links each requirement to its tests and eval thresholds.

## Why

Hours and evidence come from records, not from memory. A person approves test intent, and no agent can.

## How

| File | What it holds |
|---|---|
| `store.py` | The log. Events: `activity`, `start`, `stop`, `row`, `measured` and `reflection`. Text fields refuse PII. Activity events go to an ignored file |
| `report.py` | Prep, build and total minutes, rows for each requirement, and the log page. Active time leaves out gaps longer than `idle_gap_min` |
| `sessions.py` | Active minutes from the Claude Code session logs of one project. Reads the `timestamp` field only |
| `trace.py` | Each requirement to its tests (`pytest.mark.req`) and eval thresholds (`req:`). Statuses: traced, not built, no threshold, eval not run, eval no data, eval failed, demo only |
| `acceptance.py` | The trace plus the approval of each acceptance intent. With `--strict`, exit 1 while a Must has no approval |
| `approve.py` | A person approves intent in a terminal, one requirement at a time. With no terminal it changes nothing |
| `config.py` | The `[worklog]` table. `{app}` is the app folder |
| `__main__.py` | Command `devkit-worklog`. Exit 2 when a row or a reflection is refused |

- **Run:** `uv run pytest plugins/work-log`: runs the tests of this folder.
