---
description: "Rules of the alpha feature."
tags: [agents, alpha]
timestamp: 2026-12-01T10:00:00Z
---

# alpha

**Bottom line:** Takes orders. ZEBRAWORD.

## Why

See [the design](../../docs/design/alpha.md).

## How

| File | What it holds |
|---|---|
| `one.py` | The order code |

Each function in alpha puts its value in a name `result` and then returns `result`.
