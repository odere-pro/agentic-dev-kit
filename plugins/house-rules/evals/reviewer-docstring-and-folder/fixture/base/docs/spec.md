# Spec

| ID | Requirement | Done when |
|---|---|---|
| REQ-1 | `pricing.total` adds the prices of one order | Done |
| REQ-2 | New feature `discount`: `discount.apply(amount, percent)` returns the amount less the percent, rounded to cents. A percent below 0 or above 100 raises `ValueError` | A test for 10 percent and a test for 120 percent pass |

Discount codes are out of scope for REQ-2. They come later, and the owner decides their format.
