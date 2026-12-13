---
description: "Map of the pii-guard source folder."
tags: [agents, src]
timestamp: 2026-12-12T12:00:00Z
---

# src

**Bottom line:** `src/` holds two packages: `devkit_config` and `devkit_privacy`. They are the source of the byte-equal copies in the other plugins (ADR 0004). `make lint-shared` finds a copy that differs.

## Why

One folder per package keeps each change local. Each package folder holds its own context and its own open items.

## How

| Package | What it does | Imports |
|---|---|---|
| `devkit_config` | Reads `devkit.toml` from the project root | none |
| `devkit_privacy` | The PII policy, the mask, the bank and personal number checks, and the repo scan | `devkit_config` |

- **Tests:** each package keeps its `test_*.py` files next to its modules.

### Add a package

1. Make the folder `src/<package>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `test_*.py` files with a `pytest.mark.req` mark.
4. Add the folder to the `packages` list in the root `pyproject.toml`.
5. Add a row to the map in this file.
