---
name: dataset
description: "Make the synthetic data and eval cases of an app with a seeded generator: same seed, same bytes. Use when asked to make, extend or fix synthetic data, test bundles or eval cases for an app that has an eval folder."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash(uv run python -m devkit_evals.labels check*), Bash(PYTHONPATH=* python3 -m devkit_evals.labels*), Bash(uv run python -m pytest*)
---

# dataset

Make cases that code can regenerate. The owner writes the labels and the thresholds.

## Steps

1. Read `<app>/eval/cases.yaml` and the data spec. Note the tag counts the spec asks for.
2. Write the generator test first. Same seed must give the same bytes. Run it and see it fail.
3. Write the generator. Take the seed as an argument. Use no clock and no unseeded random value.
4. Write generated data only under `data/synthetic/`. Write test inputs only under `tests/fixtures/`.
5. Add each new case to `cases.yaml` with `split: dev`. Copy the expected values from the spec.
6. Check the labels: `uv run python -m devkit_evals.labels check --app <app>`. Without `uv`, replace `uv run python -m` with `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`. Fix each problem in the generator, not in the labels.
7. Report the case count per tag and per split.

## Rules

- Never edit `thresholds.yaml`. The owner sets each bar.
- Never edit a label the owner wrote. Write a case the owner can label, or ask.
- Never freeze the test split. The owner runs `labels freeze`.
- Never change a case in the `test` split. A changed digest stops the eval.
- Never put real personal data in a case. Generate every value.
