---
description: "Eval package: cases, runner, metrics, cost, notes and reports of one app."
tags: [agents, devkit_evals]
timestamp: 2026-12-12T12:00:00Z
---

# devkit_evals

**Bottom line:** `devkit_evals` runs the eval cases of one app on one model or one model chain and writes the report.

## Why

An eval result must come from code, with the same cases and the same thresholds each time. Notes and reports hold ids, counts, hashes and timings, never case text.

## How

| File | What it holds |
|---|---|
| `cases.py` | Schemas of `eval/cases.yaml` and `eval/thresholds.yaml`, and the digest of the held-out test split in `eval/test.sha256`. Tune on `dev` only |
| `labels.py` | `check` prints one line for each label problem and exits 1 on any. `freeze` writes `eval/test.sha256` over the test split |
| `runner.py` | Runs an injected async task for each case, `runs` times, with an app scorer. The model task and the baseline task see the same cases in id order. `run_eval` does not start when the held-out cases changed after `labels freeze` |
| `chain.py` | Runs one case down a model chain. The next model starts when a model fails or goes over its limit |
| `selection.py` | Picks the model or the chain of a run. Chain N is entry N under `roles.<role>.chains` in `models.yaml`. A run-1 `pairs:` entry N is chain N of 2 models. A route with `key_env` needs that variable. The error names the variable, never a value |
| `calls.py` | One row for each model call in `eval/calls.jsonl`: ids, model label, token counts and timings, never text. A task that calls the gateway returns `traced(output, *gateway_results)` |
| `cost.py` | Tokens, cost and latency for each model call. Prices come from `models.<label>.price` in `models.yaml`. A model without a price prints `cost: no price`. Exit 2 when the files are bad or hold no calls |
| `metrics.py` | pass^k, Cohen's kappa, the Wilson interval and percentiles in plain Python |
| `notes.py` | Run notes: run size, warm-up time, file hashes before and after the run, and failed thresholds. A threshold that fails on one split shows with the split name, such as `pass_k (dev)`. An app adds lines through a `module:function` of (report, cases) |
| `report.py` | The report: run facts, label agreement, counts with Wilson intervals, each miss and the verdicts. A real run writes `eval/RESULTS.md`, a sample run writes `eval/RESULTS.sample.md` |
| `run.py` | Command `python -m devkit_evals.run`. Exit 0 when each threshold passes, 1 when one fails or has no data, 2 when the eval cannot start |

- **Run:** `uv run pytest plugins/eval-kit`: runs the tests of this folder.
- **Tests:** `test_*.py` next to the modules. No test calls a model.
