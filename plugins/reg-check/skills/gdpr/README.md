---
description: "The guide to the gdpr skill of reg-check, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# gdpr

The GDPR rules as one skill with a code checker.

## What it does

The skill runs the checker for `gdpr` on one app. The checker reports each rule as PASS, FAIL, WARN or REVIEW, with file and line. The model answers each REVIEW row from the files that the row names. The document has 12 rules. Code checks 10 of them. A person reviews 2 of them.

## Commands

```bash
uv run python -m devkit_regcheck --reg gdpr --app <app>
uv run python -m devkit_regcheck --reg gdpr --app <app> --strict
```

The second command exits 1 when a REVIEW row is open.

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/rules/gdpr.py` | `src/devkit_regcheck/test_rule_modules.py` |

## Evals

- `reg-gdpr-behaviour`
- `reg-gdpr-confusion-newsletter`
- `reg-gdpr-confusion-shop-log`
- `reg-gdpr-no-compliance-claim`
- `reg-gdpr-trigger`

## References and examples

- [references/rules.md](references/rules.md) shows what a violation of each rule looks like.
- [examples/demo.md](examples/demo.md) shows the checker output on the demo app of the plugin tests.

## Limits

The checker finds only what code can find. A pass is not proof of compliance. This skill is not legal advice.
