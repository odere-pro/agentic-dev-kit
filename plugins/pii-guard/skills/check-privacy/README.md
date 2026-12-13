# check-privacy

Runs the privacy checks and reports counts and places, never values.

## What it does

Code scans the repo for PII-shaped strings, secrets and hidden tracked files, and runs the GDPR rules. The model runs the 4 commands and puts the counts in one table.

## Commands

```bash
uv run python -m devkit_privacy.scan
gitleaks dir . --no-banner --redact
git ls-files -ci --exclude-standard
uv run python -m devkit_regcheck --reg gdpr --app all
```

## Code

| Module | Test |
|---|---|
| `src/devkit_privacy/scan.py` | `src/devkit_privacy/test_scan.py` |
| `src/devkit_privacy/policy.py` | `src/devkit_privacy/test_policy.py` |
| `../reg-check/src/devkit_regcheck/__main__.py` | `../reg-check/src/devkit_regcheck/test_regcheck.py` |

## Evals

- `check-privacy-trigger`
- `check-privacy-bank`

## References and examples

- [references/kinds.md](references/kinds.md) lists the PII kinds and the allowed places.
- [examples/scan.md](examples/scan.md) shows the scan output on this repo.

## Limits

The scan finds shapes, not meaning. A name in free text is not a finding. Step 4 needs the `reg-check` plugin. The result is not a compliance statement.
