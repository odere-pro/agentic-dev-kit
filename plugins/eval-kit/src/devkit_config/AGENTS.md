---
description: "Reads devkit.toml from the project root with the standard library only."
tags: [agents, devkit_config]
timestamp: 2026-12-12T12:00:00Z
---

# devkit_config

**Bottom line:** `devkit_config` finds the project root and reads one table of `devkit.toml` over the defaults of the caller.

## Why

Hooks run with the standard library only, so this package uses no other import. Each plugin and each lint reads its settings through it.

## How

| File | What it holds |
|---|---|
| `__init__.py` | `project_root` and `table`. The root is `CLAUDE_PROJECT_DIR` when Claude runs a hook, else the nearest folder upward with `devkit.toml`, else the current folder. A missing file or table gives the defaults of the caller |
| `strict.py` | `require_map` and the type checks of a closed schema. A wrong key or type raises `SchemaError` with the path of the value |
| `yaml_subset.py`, `yaml_block.py`, `yaml_scalar.py` | `load` reads the subset of YAML that the kit uses: maps, lists, flow values and block text. `ambiguous` says what a value with two readings does |
| `yaml_dump.py` | `dump` writes data back as the same YAML subset, and quotes each unsafe value |

- **Copies:** `pii-guard` holds the source. Each plugin that reads `devkit.toml` holds a byte-equal copy of this folder in its own `src/`. Change the source, then copy the folder. `make lint-shared` fails when a copy differs.
- **Run:** `uv run pytest plugins/pii-guard/src/devkit_config`: runs the tests of this folder.
