---
description: "The hard rules of the shop."
tags: [agents, docs]
timestamp: 2026-12-01T10:00:00Z
---

# Shop

**Bottom line:** A small shop with one package for each feature.

## Hard rules

1. Test first. Each test has a requirement mark.
2. Amounts are `Decimal` values in cents.

## Context layers

| Layer | What | Where | When |
|---|---|---|---|
| L0 | The hard rules | `AGENTS.md` | Always |
| L1 | The rules of the kit | The session hook | Always |
| L2 | The rules of one folder | `src/AGENTS.md` and each folder `AGENTS.md` | Before a change |
| L3 | The spec and the design | `docs/spec` and `docs/design` | When L0 to L2 do not answer |
| L4 | The skills | The skills of the plugins | When a step needs them |
