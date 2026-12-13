---
name: check-privacy
description: "Run the counts-only privacy checks and report numbers, never content. Use before a commit, before an export, after adding data, fixtures, docs or prompts, or when asked if the repo holds personal data."
allowed-tools: Bash(make privacy-check), Bash(uv run python -m devkit_privacy.check*), Bash(PYTHONPATH=* python3 -m devkit_privacy.check*)
---

# check-privacy

Report counts and places. Never report a value.

## Steps

1. Run the one command. Use `make privacy-check` if the Makefile has it. Else use `uv run python -m devkit_privacy.check`. Else use `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_privacy.check`.
2. Report its output as it is. Each step must show 0, or a `skipped:` reason.
3. A `skipped:` line is not a pass. Say which check did not run.

## Rules

- Never print a value from a match. Report the step, the count and the `file:line` only.
- Do not open a file that a count names, unless the owner asks.
- Allowed places come from `[privacy]` in `devkit.toml`. Default: `data/synthetic/` and `tests/fixtures/`.

## Sample

```
check-privacy
1 pii-scan   0
2 secrets    0 leaks
3 hidden     0
4 gdpr       PASS 7, REVIEW 2, FAIL 0
Result: no personal data found by these checks. This is not a compliance statement.
```
