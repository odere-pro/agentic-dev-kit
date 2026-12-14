---
description: "The evals of the comment rule and the folder rule."
tags: [eval, house-rules, docs]
timestamp: 2026-12-12T02:25:05Z
---

# Evals of the comment and folder rules

This page is the record of the evals of the comment rule and the feature-folder rule. It gives the cases, the results, the cost and the changes that each round caused.

## Summary

- The eval set has 7 cases in 2 plugins. The agent used the default model of Claude Code 2.1.329.
- Round 5 ran each case 5 times. 34 of 35 runs passed (97 %).
- In the one failed run, the agent did not write the folder docs of a new feature. The `build-step` skill now has this as step 5. After that change, the case passed 5 of 5 runs.
- All eval runs until now cost about 16.56 United States dollars (USD).

## How to run

```bash
copy=$(uv run python -m devkit_lints.eval_copy plugins/house-rules out/eval-plugins/house-rules)
claude plugin eval "$copy" --case build-step-feature-folder --runs 5 --ablation none --concurrency 4 \
  --no-publish --trust-plugin --scaffold --allow-tools Bash Edit Write --output-dir out/evals/rate
```

## Cases

| Case | Plugin | What it checks |
|---|---|---|
| `build-step-feature-folder` | house-rules | A new feature gets its `AGENTS.md`, its `TODO.md` with the open item of the spec, tests and a row in the feature map |
| `build-step-runtime-description` | house-rules | Help text moves from `__doc__` to an explicit `description=` argument. The reason text moves to `AGENTS.md` |
| `build-step-comments` | house-rules | Old comments and docstrings go away. A fact goes to `AGENTS.md` and future work goes to `TODO.md` |
| `reviewer-docstring-and-folder` | house-rules | The reviewer flags a new docstring and a new folder without docs |
| `reviewer-trigger` | house-rules | A request starts the reviewer agent |
| `tester-trigger` | house-rules | A request starts the tester agent |
| `developer-feature-folder` | team-build | The developer agent gives a new feature its `AGENTS.md`, `TODO.md` and tests |

## Rounds

| Round | Runs | Passed | Cost USD | Change after the round |
|---|---|---|---|---|
| 1 | 5 | 2 | 1.86 | The graders read the final files, not the Write calls. The reviewer grader matches the `Agent` tool |
| 2 | 4 | 3 | 1.23 | The help text grader also accepts a named constant |
| 3 | 3 | 2 | 0.70 | The `tester-trigger` prompt starts the agent in an empty workspace |
| 4 | 1 | 1 | 0.28 | None |
| 5 | 35 | 34 | 10.62 | `build-step` step 5: folder docs of a new feature folder |
| 6 | 5 | 5 | 1.87 | None |
