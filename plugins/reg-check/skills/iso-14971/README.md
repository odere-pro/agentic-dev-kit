---
description: "The guide to the iso-14971 skill of reg-check, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# iso-14971

The ISO 14971 risk management rules as one skill with a code checker.

## What it does

The skill runs the checker for `iso-14971` on one app. The checker reports each rule as PASS, FAIL, WARN or REVIEW, with file and line. The model answers each REVIEW row from the files that the row names. The document has 4 rules. Code checks 2 of them. A person reviews 2 of them.

## Commands

```bash
uv run python -m devkit_regcheck --reg iso-14971 --app <app>
uv run python -m devkit_regcheck --reg iso-14971 --app <app> --strict
```

The second command exits 1 when a REVIEW row is open.

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/rules/iso_14971.py` | `src/devkit_regcheck/test_rule_modules.py` |

## Evals

- `reg-iso-14971-trigger`

## References and examples

- [references/rules.md](references/rules.md) shows what a violation of each rule looks like.
- [examples/demo.md](examples/demo.md) shows the checker output on the demo app of the plugin tests.

## Limits

The checker finds only what code can find. A pass is not proof of compliance. This skill is not legal advice.
