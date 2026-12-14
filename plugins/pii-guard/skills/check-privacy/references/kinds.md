---
description: "A reference of the check-privacy skill: PII kinds and allowed places."
tags: [reference, pii-guard, skills]
timestamp: 2026-12-13T20:57:59Z
---

# PII kinds and allowed places

The key `kinds` in `devkit.toml`, table `[privacy]`, selects the kinds.

| Kind | What the scan stops |
|---|---|
| `pnr` | A valid Swedish personal identity number |
| `email` | An email address |
| `phone` | A phone number of 9 or 10 national digits |
| `iban` | A bank account number that passes the mod-97 check |
| `card` | A card number that passes the Luhn check |
| `account` | 6 to 20 digits after an account label |

| Key in `[privacy]` | Default | Use |
|---|---|---|
| `allowed_dirs` | `data/synthetic`, `tests/fixtures` | Folders where PII-shaped text is allowed |
| `allowed_paths` | none | Glob patterns of paths where PII-shaped text is allowed |
| `allowlist` | `.pii-allowlist` | A file of exact strings that the scan ignores |

The scan prints a count and a `file:line` for each finding. It never prints the value.
