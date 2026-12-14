---
description: "The design of the pricing feature."
tags: [design, pricing]
timestamp: 2026-12-01T10:00:00Z
---

# Pricing design

**Bottom line:** `total` is a pure function. The fee rule lives in `pricing`, and `money` only rounds.

## Interface

- `total(prices: list[Decimal]) -> Decimal`
