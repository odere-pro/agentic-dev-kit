---
name: eval-run
description: "Run an app's eval set against one model or one model chain and write the results file with counts and every miss. Use after a change to a prompt, a model in models.yaml or the merge rules, or when asked how well an app works. Takes CHAIN or MODEL."
allowed-tools: Read, Glob, Grep, Bash(uv run python -m devkit_evals.run*), Bash(uv run python -m devkit_evals.cost*), Bash(PYTHONPATH=* python3 -m devkit_evals.run*), Bash(PYTHONPATH=* python3 -m devkit_evals.cost*)
---

# eval-run

Run the eval and report the counts. Give exactly one of `CHAIN` or `MODEL`. `PAIR=<n>` is the same option as `CHAIN=<n>`.

## Steps

1. Pick one input. `CHAIN=<n>` selects chain n of `models.yaml`. The chain tries its models in order. `MODEL=<ref>` selects one model.
2. Run: `uv run python -m devkit_evals.run --app <app> --models models.yaml --task <module:function> --chain <n>`. For one model, use `--model <ref>` in place of `--chain <n>`. Without `uv`, replace `uv run python -m` with `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`.
3. On exit 2, read the message. It names a missing option, an unknown chain or an empty key variable. For an unknown chain, it lists the chain numbers that exist. Tell the owner to set the variable. Never print its value.
4. Read `<app>/eval/RESULTS.chain-<n>.md` for a chain run. Read `<app>/eval/RESULTS.md` for a model run.
5. Report the exit code, each threshold status and the miss count. Name the model that answered each miss.

## Rules

- Exit 0 means all thresholds pass, overall and on each split. Exit 1 means one failed or had no data, overall or on one split. Exit 2 means the run did not start.
- A chain with a cloud model and an empty key variable stops with exit 2 before any call.
- Never edit labels or thresholds. Never freeze the test split.
- Never name a model that the run did not use.
- Never print a key. Name the variable only.
- Run each chain once per request. A second run needs a changed prompt, model or rule.
