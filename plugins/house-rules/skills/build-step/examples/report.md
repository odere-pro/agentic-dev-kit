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
RED   uv run pytest -k total: 1 failed, AttributeError: no command "total"
GREEN uv run pytest -k total: 1 passed
verify: PASS make check (exit 0)
Left: nothing
```
