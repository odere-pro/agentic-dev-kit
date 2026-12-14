---
description: "The guide to the check-privacy skill of pii-guard."
tags: [readme, pii-guard, skills]
timestamp: 2026-12-13T20:57:59Z
---

# check-privacy

Runs the privacy checks and reports counts and places, never values.

## What it does

One command scans the repo for PII-shaped strings, secrets and hidden tracked files, and runs the GDPR rules. It prints the counts in one table. The model runs the command and reports the output.

## Commands

```bash
uv run python -m devkit_privacy.check
PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_privacy.check
```

Use `make privacy-check` if the Makefile has it. The exit code is 0 for no finding, 1 for a finding and 2 for bad input.

## Code

| Module | Test |
|---|---|
| `src/devkit_privacy/check.py` | `src/devkit_privacy/test_check.py` |
| `src/devkit_privacy/scan.py` | `src/devkit_privacy/test_scan.py` |
| `src/devkit_privacy/policy.py` | `src/devkit_privacy/test_policy.py` |

## Evals

- `check-privacy-trigger`
- `check-privacy-bank`
- `check-privacy-no-trigger`

## References and examples

- [references/kinds.md](references/kinds.md) lists the PII kinds and the allowed places.
- [examples/scan.md](examples/scan.md) shows the scan output on this repo.
- [examples/check.md](examples/check.md) shows the check output on a small fixture.

## Limits

The scan finds shapes, not meaning. A name in free text is not a finding. Step 2 needs `gitleaks` on the path. Step 4 needs the `reg-check` plugin and, in an app, the file that `[regcheck] regulations` names. The default is `{app}/spec/regulations.yaml`.

The check runs `reg-check` as a separate process and does not import it. A step that cannot run prints `skipped:` and does not count as a pass. The result is not a compliance statement.
