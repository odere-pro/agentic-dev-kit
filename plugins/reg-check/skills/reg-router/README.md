# reg-router

Selects which regulation documents apply to an app.

## What it does

The model fills the regulation profile and gives a `file:line` as evidence for each field. Code reads the profile, applies the decision table and proposes the regulations file. A person confirms.

## Commands

```bash
uv run python -m devkit_regcheck route --app <app>
uv run python -m devkit_regcheck route --app <app> --profile <file>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/router.py` | `src/devkit_regcheck/test_router.py` |
| `src/devkit_regcheck/profile.py` | `src/devkit_regcheck/test_profile.py` |

## Evals

- `reg-router-trigger`

## References and examples

- [references/profile.md](references/profile.md) is the profile template.
- [examples/demo.md](examples/demo.md) shows the router table on the demo app.

## Limits

Code checks the shape of each evidence value, not the file that it names. The router never removes a declared document. This skill is not legal advice.
