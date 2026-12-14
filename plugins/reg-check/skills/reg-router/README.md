---
description: "The guide to the reg-router skill of reg-check."
tags: [readme, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# reg-router

Selects which regulation documents apply to an app.

## What it does

The model fills the regulation profile and gives a `file:line` as evidence for each field. Code reads the profile, checks each evidence value, applies the decision table and proposes the regulations file. A person confirms.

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
- `reg-router-behaviour`

## References and examples

- [references/profile.md](references/profile.md) is the profile template.
- [examples/demo.md](examples/demo.md) shows the router table on the demo app.

## Limits

Code checks that the cited file exists and has the cited line. It does not check that the line proves the value. The router never removes a declared document. This skill is not legal advice.
