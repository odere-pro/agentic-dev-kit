---
description: "The requirements of an order."
tags: [spec, pricing]
timestamp: 2026-12-01T10:00:00Z
---

# Orders

**Bottom line:** An order total is the sum of the prices, and from PRICE-02 also the delivery fee.

| ID | Requirement |
|---|---|
| PRICE-01 | `pricing.total` adds the prices of one order |
| PRICE-02 | The total adds a delivery fee of 4.90 when the prices add to less than 50.00 |
