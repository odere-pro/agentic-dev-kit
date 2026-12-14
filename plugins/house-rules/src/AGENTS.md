---
description: "Map of the house-rules source folder."
tags: [agents, src]
timestamp: 2026-12-12T12:00:00Z
---

# src

**Bottom line:** `src/` holds four packages: `devkit_lints`, `devkit_context`, `devkit_config` and `devkit_privacy`. The last two are copies that let this plugin run from its own folder alone (ADR 0004). Edit the source in `pii-guard`, never the copy.

## Why

One folder per package keeps each change local. Each package folder holds its own context and its own open items.

## How

| Package | What it does | Imports |
|---|---|---|
| `devkit_lints` | House lints, the slice check, the evidence page, test intent and mutation | `devkit_config`, `devkit_privacy`, `devkit_context` |
| `devkit_context` | The front matter block parser and writer, and the command `devkit-context` | `devkit_lints`, `devkit_config` |
| `devkit_config` | Byte-equal copy from `plugins/pii-guard/src`. Reads `devkit.toml`, the YAML subset and the closed schema | none |
| `devkit_privacy` | Byte-equal copy from `plugins/pii-guard/src`. The PII policy, the mask and the repo scan | `devkit_config` |

- **Tests:** each package keeps its `test_*.py` files next to its modules.

### Add a package

1. Make the folder `src/<package>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `test_*.py` files with a `pytest.mark.req` mark.
4. Add the folder to the `packages` list in the root `pyproject.toml`.
5. Add a row to the map in this file.
