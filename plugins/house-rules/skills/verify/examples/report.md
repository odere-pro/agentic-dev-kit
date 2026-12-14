---
description: "An example of the verify skill: a report with one failed check."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: a report with one failed check

```text
verify: 2 files changed (src/calc/total.py, src/calc/tests/test_total.py)
PASS make lint (All checks passed)
FAIL make test: src/calc/tests/test_total.py:14 assert 331 == 330
PASS make lint-tests (0 findings)
Left: fix the failed checks and run them again: make test
```

Exit code: 1.
