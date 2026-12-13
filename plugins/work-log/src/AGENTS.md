---
description: "Map of the work-log source folder."
tags: [agents, src]
timestamp: 2026-12-12T12:00:00Z
---

# src

**Bottom line:** `src/` holds one package, `devkit_worklog`.

## Why

One folder per package keeps each change local. Each package folder holds its own context and its own open items.

## How

| Package | What it does | Imports |
|---|---|---|
| `devkit_worklog` | The AI work log, the requirement trace and the approval of test intent | `devkit_config`, `devkit_privacy` |

- **Tests:** each package keeps its `test_*.py` files next to its modules.

### Add a package

1. Make the folder `src/<package>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `test_*.py` files with a `pytest.mark.req` mark.
4. Add the folder to the `packages` list in the root `pyproject.toml`.
5. Add a row to the map in this file.
