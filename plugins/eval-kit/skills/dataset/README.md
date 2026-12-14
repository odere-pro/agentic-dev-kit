---
description: "The guide to the dataset skill of eval-kit."
tags: [readme, eval-kit, skills]
timestamp: 2026-12-13T20:57:59Z
---

# dataset

Makes the synthetic data and the eval cases of an app with a seeded generator.

## What it does

The model writes a generator and its test. The same seed gives the same bytes. Code checks the labels. The owner writes the labels and the thresholds.

## Commands

```bash
uv run python -m devkit_evals.labels check --app <app>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_evals/labels.py` | `src/devkit_evals/test_labels.py` |
| `src/devkit_evals/cases.py` | `src/devkit_evals/test_cases.py` |

## Evals

- `dataset-trigger`
- `dataset-behaviour`
- `dataset-no-trigger`

## References and examples

- [references/ownership.md](references/ownership.md) shows who can change each eval file.
- [examples/generator-test.md](examples/generator-test.md) shows the first test of a seeded generator.

## Limits

The skill does not write a label, a threshold or a case of the test split. Code does not write the generator.
