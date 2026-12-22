---
description: "Map of the storybook-kit source folder."
tags: [agents, src]
timestamp: 2026-12-22T12:00:00Z
---

# src

**Bottom line:** `src/` holds one package: `devkit_storybook`. It reads a project and prints the facts, the faults and the state of the references. It writes no file.

## Why

One folder per package keeps each change local. The package folder holds its own context and its own open items.

## How

| Package | What it does | Imports |
|---|---|---|
| `devkit_storybook` | The facts of each Storybook, the audit of its files, and the check of the cited sources | none |

- **Tests:** the package keeps its `test_*.py` files next to its modules. The fixtures are in `plugins/storybook-kit/tests/fixtures/`.

### Add a package

1. Make the folder `src/<package>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `test_*.py` files with a `pytest.mark.req` mark.
4. Add the folder to the `packages` list in the root `pyproject.toml`.
5. Add a row to the map in this file.
