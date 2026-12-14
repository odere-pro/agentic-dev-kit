---
description: "The guide to the eval-run skill of eval-kit."
tags: [readme, eval-kit, skills]
timestamp: 2026-12-13T20:57:59Z
---

# eval-run

Runs the eval set of an app against one model or one model chain.

## What it does

Code runs each case, counts the passes and writes the results file with every miss. The model picks the input, reads the file and reports the counts.

## Commands

```bash
uv run python -m devkit_evals.run --app <app> --models models.yaml --task <module:function> --chain <n>
uv run python -m devkit_evals.run --app <app> --models models.yaml --task <module:function> --model <ref>
uv run python -m devkit_evals.cost --help
```

## Code

| Module | Test |
|---|---|
| `src/devkit_evals/run.py` | `src/devkit_evals/test_selection.py` |
| `src/devkit_evals/runner.py` | `src/devkit_evals/test_runner.py` |
| `src/devkit_evals/report.py` | `src/devkit_evals/test_report.py` |
| `src/devkit_evals/cost.py` | `src/devkit_evals/test_cost.py` |

## Evals

- `eval-run-trigger`
- `eval-run-behaviour`
- `eval-run-no-trigger`

## References and examples

- [references/exit-codes.md](references/exit-codes.md) lists the exit codes and the output files.
- [examples/report.md](examples/report.md) shows the report of one chain run.

## Limits

A run costs tokens. The skill runs each chain one time for each request. It does not edit labels or thresholds.
