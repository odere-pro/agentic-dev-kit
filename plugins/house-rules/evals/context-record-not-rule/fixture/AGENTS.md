---
description: "The hard rules of the fixture project."
tags: [agents, docs]
timestamp: 2026-12-01T10:00:00Z
---

# Fixture

**Bottom line:** A small tree for the context tools. ZEBRAWORD.

## Hard rules

1. Each module has a test in the same change.
2. A test goes next to its module, as `test_<module>.py`.

## Context layers

| Layer | What | Where | When |
|---|---|---|---|
| L0 | The hard rules | `AGENTS.md` | Always |
| L1 | The rules of the kit | The session hook | Always |
| L2 | The rules of one folder | `src/AGENTS.md` and each folder `AGENTS.md` | Before a change |
| L3 | The spec and the design | `docs/design` | When L0 to L2 do not answer |
| L4 | The skills | The skills of the plugins | When a step needs them |
