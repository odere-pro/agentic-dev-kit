---
description: "A reference of the compliance-review skill: severity, status and exit code."
tags: [reference, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Severity, status and exit code

| Severity or kind | Status | Exit code |
|---|---|---|
| critical, high | `FAIL` | 1 |
| medium, low | `WARN` | 0 |
| review rule, open | `REVIEW` | 0, or 1 with `--strict` |
| review rule, answered | `ANSWERED` | 0 |
| a rule that waits for a requirement | `SKIP` | 0 |
| a check that cannot run | `ERROR` | 2 |

Each finding prints `file:line`, the rule ID, the severity, a `why:` line and a `fix:` line. A stale answer counts as open.
