---
description: "An example of the dataset skill: the first test of a generator."
tags: [example, eval-kit, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: the first test of a generator

Write this test before the generator. It fails until the generator takes a seed and uses no clock.

```python
import pytest

from app.synthetic import make_cases


@pytest.mark.req("EVAL-01")
def test_same_seed_gives_the_same_bytes() -> None:
    assert make_cases(seed=7) == make_cases(seed=7)
    assert make_cases(seed=7) != make_cases(seed=8)
```

Then check the labels:

```bash
uv run python -m devkit_evals.labels check --app <app>
```
