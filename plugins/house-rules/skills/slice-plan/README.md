# slice-plan

Splits one requirement or one feature into small slices before any code.

## What it does

The model reads the budget and at most 10 files, then writes one plan file. After the code exists, the slice check counts the production lines and the requirement IDs of the change.

## Commands

```bash
uv run python -m devkit_lints.slice_check --base HEAD --report
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/slice_check.py` | `src/devkit_lints/test_slice_check.py` |
| `src/devkit_lints/changed_files.py` | `src/devkit_lints/test_slice_check.py` |

## Evals

- `slice-plan-trigger`
- `slice-plan-small-fix`
- `slice-plan-large-feature`

## References and examples

- [references/budget.md](references/budget.md) gives the keys of the slice budget and what counts as a production line.
- [examples/plan.md](examples/plan.md) shows a plan of 2 slices.

## Limits

The skill writes the plan file only. A line estimate is a guess of the model. No code checks the plan file before the code exists.
