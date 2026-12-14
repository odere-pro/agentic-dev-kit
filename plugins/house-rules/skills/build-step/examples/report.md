---
description: "An example of the build-step skill: one step for the requirement REQ-1."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: one step for the requirement REQ-1

The test comes first:

```python
import pytest

from calc.cli import main


@pytest.mark.req("REQ-1")
def test_total_prints_the_sum_in_cents(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["total", "1.10", "2.20"]) == 0
    assert capsys.readouterr().out == "330\n"
```

The report of the step:

```text
build-step: REQ-1
RED   src/calc/tests/test_total.py::test_total_prints_the_sum_in_cents: failed at 2026-01-01T09:01:00+00:00
GREEN src/calc/tests/test_total.py::test_total_prints_the_sum_in_cents: passed at 2026-01-01T09:02:00+00:00
red-green: REQ-1 1 tests, all red then green
verify: PASS make check (exit 0)
Left: nothing
```
