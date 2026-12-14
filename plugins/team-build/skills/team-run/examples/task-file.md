---
description: "An example of the team-run skill: a task file and a blocked task."
tags: [example, team-build, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: a task file and a blocked task

A task file has one row for each task. A task is done when each acceptance command exits with code 0.

```text
| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | Read the new document type | `app/src/app/reader.py` | `uv run pytest -k reader` | done |
| T2 | Show the new type in the report | `app/src/app/cli.py` | `uv run pytest -k report`; `make lint` | open |
```

After 2 fix rounds, a task that still fails goes to the blocked file. Solo mode writes it with `python -m devkit_tasks block`. The delivery workflow writes the same line without the reason.

```text
- T2: blocked after 2 fix rounds. Exit codes: 1, 0. Reason: the report needs a design change
```

[solo-run.md](solo-run.md) shows the commands of solo mode on a task file.
