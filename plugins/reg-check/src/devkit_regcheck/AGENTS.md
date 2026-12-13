---
description: "Regulation checks: rule registry, runner, router, profile, drift and AI inventory."
tags: [agents, devkit_regcheck]
timestamp: 2026-12-12T12:00:00Z
---

# devkit_regcheck

**Bottom line:** A rule is code-checked or review-only. The runner gives one status for each rule and never says compliant.

## Why

Code finds what code can find. A person or Claude answers the rest from the cited files, and drift marks an old answer STALE.

## How

| File | What it holds |
|---|---|
| `core.py` | Rule registry, findings and the runner. Statuses: PASS, FAIL, WARN, REVIEW, ANSWERED, SKIP and ERROR. ERROR exits 2 |
| `__main__.py` | Command `python -m devkit_regcheck`, with `route` and `drift`. Apps come from `[project] apps`. Exit 1 when a rule fails, or with `--strict` when a review rule is open. A WARN does not change the exit code |
| `rules/` | One module for each document. Rule IDs do not change, because skills cite them |
| `checks.py`, `checks_ast.py` | Code checks that several regulations share. Each gives findings for one rule id |
| `config.py` | The `[regcheck]` table. Paths are relative to the project root. `{app}` is the app folder. An empty path makes the rule that needs it fail with the key name |
| `profile.py` | The regulation profile: closed fields, each with a value and `file:line` evidence. A field without evidence is `unknown` |
| `router.py`, `router.md.tmpl` | One decision table from profile fields to a mark for each document: `applies`, `limited`, `not now`, `if scope changes`. It never removes a declared document |
| `drift.py` | RC-15: marks a review answer STALE when its cited `path:line` or `path:line#hash` is gone or changed |
| `chains.py` | Model chains under `roles.<role>.chains` in the models file |
| `loader.py` | Runs the models loader of the target in a child process, so this interpreter never imports target code |
| `ai_inventory.py` | Renders the `[regcheck] ai_inventory` page from code. Exit 1 on an owner gap, an unknown model or role, or a provider import outside `gateway_factory` |
| `skills.py`, `skill.md.tmpl` | Renders the regulation skills and `reg-router` from the registry, so the skill tables and the code do not drift |
| `skill_docs.py`, `readme.md.tmpl`, `example.md.tmpl` | Renders the `README.md` and `examples/demo.md` of each regulation skill. The example is the output of the checker on `tests/fixtures/demo`. `skills.py` reports a file that is out of date |

- **Run:** `uv run pytest plugins/reg-check`: runs the tests of this folder.
- **Tests:** `test_*.py` next to the modules. `conftest.py` gives a writable copy of the demo project.
