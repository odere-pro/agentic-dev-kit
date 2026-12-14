---
description: "The guide to the slice-plan skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# slice-plan

Splits one requirement or one feature into small slices before any code.

## What it does

The command `--budget` prints the budget. The model reads at most 10 files and writes one plan file. The command `--plan` checks the file: the budget line, the numbering, the 5 fields, the line estimates and the number of IDs. The model can write the file again once. After the code exists, the slice check counts the production lines and the requirement IDs of the change.

## Commands

```bash
make slice-check ARGS=--budget
make slice-check ARGS="--plan out/slice-plan.md"
uv run python -m devkit_lints.slice_check --base HEAD --report
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/slice_check.py` | `src/devkit_lints/test_slice_check.py` |
| `src/devkit_lints/slice_plan.py` | `src/devkit_lints/test_slice_plan.py` |
| `src/devkit_lints/changed_files.py` | `src/devkit_lints/test_slice_check.py` |

## Evals

- `slice-plan-trigger`
- `slice-plan-small-fix`
- `slice-plan-large-feature`
- `slice-plan-no-trigger`

## References and examples

- [references/budget.md](references/budget.md) gives the keys of the slice budget and what counts as a production line.
- [examples/plan.md](examples/plan.md) is a plan of 2 slices that the checker passes.
- [examples/check.md](examples/check.md) shows the output of `--budget` and of `--plan`.

## Limits

The skill writes the plan file only. A line estimate is a guess of the model. The checker tests the shape of the plan, not the truth of an estimate.
