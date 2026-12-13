---
description: "Map of the eval-kit source folder."
tags: [agents, src]
timestamp: 2026-12-12T12:00:00Z
---

# src

**Bottom line:** `src/` holds two packages: `devkit_evals` and `devkit_config`. The last one is a copy that lets this plugin run from its own folder alone (ADR 0004). Edit the source in `pii-guard`, never the copy.

## Why

One folder per package keeps each change local. Each package folder holds its own context and its own open items.

## How

| Package | What it does | Imports |
|---|---|---|
| `devkit_evals` | Evals of one model or one model chain: cases, runner, metrics, cost and reports | `devkit_config` |
| `devkit_config` | Byte-equal copy from `plugins/pii-guard/src`. Reads `devkit.toml`, the YAML subset and the closed schema | none |

- **Tests:** each package keeps its `test_*.py` files next to its modules.

### Add a package

1. Make the folder `src/<package>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `test_*.py` files with a `pytest.mark.req` mark.
4. Add the folder to the `packages` list in the root `pyproject.toml`.
5. Add a row to the map in this file.
