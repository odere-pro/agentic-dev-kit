---
description: "An example of the build-step skill: the red then green record of REQ-1."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: the red then green record of REQ-1

The command reads the record of the test run. It prints one `RED` line and one `GREEN` line for each test of the requirement.

```text
RED   src/calc/tests/test_total.py::test_total_prints_the_sum_in_cents: failed at 2026-01-01T09:01:00+00:00
GREEN src/calc/tests/test_total.py::test_total_prints_the_sum_in_cents: passed at 2026-01-01T09:02:00+00:00
red-green: REQ-1 1 tests, all red then green
```

Exit code: 0.

A test that never failed gets a `MISSING` line instead, and the exit code is 1.
