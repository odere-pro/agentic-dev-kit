---
description: "The guide to the compliance-review skill of reg-check."
tags: [readme, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# compliance-review

Checks a change against every regulation document that its app declares.

## What it does

The `review` command runs the router, every declared document and the drift check, and it prints one report. The model loads the skill of each document that the change touches.

The last line of the report agrees with the exit code. It says `no violations found by these N checks` only at exit 0. At exit 1 it names the reason: violations, stale answers, or open review rows under `--strict`.

## Commands

```bash
uv run python -m devkit_regcheck review --app <app>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/review.py` | `src/devkit_regcheck/test_review.py` |
| `src/devkit_regcheck/runner.py` | `src/devkit_regcheck/test_runner.py` |
| `src/devkit_regcheck/router.py` | `src/devkit_regcheck/test_router.py` |
| `src/devkit_regcheck/drift.py` | `src/devkit_regcheck/test_drift.py` |

## Evals

- `compliance-review-trigger`
- `compliance-review-behaviour`

## References and examples

- [references/statuses.md](references/statuses.md) maps each severity to a status and an exit code.
- [examples/demo.md](examples/demo.md) shows the full report on the demo app.

## Limits

Code joins the 3 outputs. The model still loads the document skills by hand. The checker finds only what code can find. This skill is not legal advice.
