# compliance-review

Checks a change against every regulation document that its app declares.

## What it does

Code runs the router, every declared document and the drift check. The model loads the skill of each document that the change touches and joins the results in one table.

## Commands

```bash
uv run python -m devkit_regcheck route --app <app>
uv run python -m devkit_regcheck --reg all --app <app>
uv run python -m devkit_regcheck drift --app <app>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/router.py` | `src/devkit_regcheck/test_router.py` |
| `src/devkit_regcheck/drift.py` | `src/devkit_regcheck/test_drift.py` |

## Evals

- `compliance-review-trigger`

## References and examples

- [references/statuses.md](references/statuses.md) maps each severity to a status and an exit code.
- [examples/demo.md](examples/demo.md) shows the 2 summary lines on the demo app.

## Limits

The model joins the 3 outputs by hand. The checker finds only what code can find. This skill is not legal advice.
