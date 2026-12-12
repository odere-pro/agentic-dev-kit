---
description: "Feature map of the shop."
tags: [agents, src]
timestamp: 2026-12-12T10:00:00Z
---

# src

**Bottom line:** `src/` holds one package for each feature.

## Why

A small folder for each feature keeps each change local.

## How

| Feature | What it does |
|---|---|
| `pricing` | The total of one order, in cents |

### Add a feature

1. Make the folder `src/<feature>/` with `__init__.py`.
2. Add `AGENTS.md` and `TODO.md` in the same change.
3. Add `tests/test_*.py`.
4. Add a row to the map in this file.
