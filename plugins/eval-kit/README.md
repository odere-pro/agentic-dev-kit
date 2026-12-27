---
description: "The guide to the plugin eval-kit: it runs an eval set against a model and writes counts, Wilson intervals and each miss."
tags: [readme, eval-kit]
timestamp: 2026-12-08T05:25:40Z
---

# eval-kit

Bottom line: eval-kit runs an eval set against a model and writes counts, Wilson intervals and every miss.

## Use it

1. Write the labels in `eval/cases.yaml` and the limits in `eval/thresholds.yaml` of your app. An agent never edits them.
2. Let Claude make more synthetic cases. Write this in Claude Code:

   ```text
   /eval-kit:dataset
   ```

3. Run the cases against one model. Replace `<ref>` with a model of your `models.yaml`. For a chain of models, write `CHAIN=1`:

   ```text
   /eval-kit:eval-run MODEL=<ref>
   ```

4. Open `eval/RESULTS.md` of your app. It gives the result of each threshold and lists every miss.
5. Change the prompt or the model, then run the same cases again. Compare the counts.

A run calls a real model, so it costs tokens.

## What it holds

- `devkit_evals.cases`: loads `cases.yaml` and `thresholds.yaml`. It checks the frozen test split.
- `devkit_evals.labels`: checks labels and freezes the test split.
- `devkit_evals.metrics`: pass@k, Cohen's kappa, Wilson interval, percentile.
- `devkit_evals.selection` and `devkit_evals.chain`: pick one model or one chain. `run_chain` tries the models in order.
- `devkit_evals.runner`: runs cases in id order, one call at a time.
- `devkit_evals.report`: writes the results file.
- `devkit_evals.calls` and `devkit_evals.cost`: record and sum tokens and latency. Calls hold numbers only.
- `devkit_evals.run`: the command-line entry point.

## Run it

```bash
PYTHONPATH=plugins/eval-kit/src uv run python -m devkit_evals.run \
  --app <app> --root <root> --runs 5 --task <module:function>
```

## Chains

- `--chain N` (`--pair N` is the same option) runs chain N of `models.yaml`. `--model REF` runs one model. Give one, never both.
- A chain holds 1 or more models in `roles.<role>.chains."<n>"`, with `switch_after_s` and `total_s` (default 10).
- A model that fails or runs over its limit gives the turn to the next model. The last model uses the rest of `total_s`.
- A chain run writes `RESULTS.chain-<n>.md` and `calls.chain-<n>.jsonl`. Each row names the model that answered.
- A cloud model with an empty key variable stops the run with exit 2 before any call.

## Rules

- The owner writes labels and thresholds. An agent never edits them.
- The test split stays frozen. The runner refuses a changed digest.
- A task error counts as a miss. The miss names the error type only.
- The package imports no other plugin.
