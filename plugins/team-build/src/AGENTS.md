---
description: "Map of the team-build source folder."
tags: [agents, src]
timestamp: 2026-12-13T12:00:00Z
---

# src

**Bottom line:** `src/` holds one package: `devkit_tasks`. It moves the solo mode of the `team-run` skill into code. The workflow scripts in `workflows/` stay JavaScript.

## Why

One folder per package keeps each change local. The package folder holds its own context and its own open items.

## How

| Package | What it does | Imports |
|---|---|---|
| `devkit_tasks` | Next task, change since the last check, acceptance check, done and blocked, for a task file | none |

- **Tests:** the package keeps its `test_*.py` files next to its modules.

### Add a package

1. Make the folder `src/<package>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `test_*.py` files with a `pytest.mark.req` mark.
4. Add the folder to the `packages` list in the root `pyproject.toml`.
5. Add a row to the map in this file.
