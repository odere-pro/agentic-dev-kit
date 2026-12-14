---
description: "Feature map of the shop."
tags: [agents, src]
timestamp: 2026-12-01T10:00:00Z
---

# src

**Bottom line:** `src/` holds one package for each feature.

## Why

A small folder for each feature keeps each change local.

## How

| Feature | What it does | Imports |
|---|---|---|
| `money` | Rounds an amount to cents | none |
| `pricing` | The total of one order, in cents | `money` |
