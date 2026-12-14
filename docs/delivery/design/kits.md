---
description: "Design card: eval-kit runs an eval on one model or one model pair."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: kits (eval-kit and team-build)

Bottom line: eval-kit runs an eval on one model or one model pair. team-build ships the 4-role delivery team, its workflow and a solo default. Stream folders: `plugins/eval-kit`, `plugins/team-build`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| EK-01 | `devkit_evals` holds `cases`, `labels`, `metrics`, `report`, `runner`, `calls`, `cost`, `run`, ported with their tests. It imports no other plugin. Paths come from `--root`, `--app` and `--models` |
| EK-02 | `run` takes `--pair N` or `--model REF`. Both, or neither, gives exit 2 before any call. An unknown pair number gives exit 2 |
| EK-03 | Pair N is entry N (from 1) of `pairs: [{default, fallback}]` in `models.yaml`, the same shape that reg-check reads |
| EK-04 | A pair run writes `RESULTS.pair-<n>.md` and `calls.pair-<n>.jsonl`. A model run writes `RESULTS.md` |
| EK-05 | The task gets `(case, selection)`. Each result row and each calls row names the model that answered, from `CallStat.model` |
| EK-06 | When a selected route has `key_env` and that variable is empty, the run stops with exit 2. The message names the variable, never a value |
| EK-07 | Tests use fake models for pair 1 and pair 2, "default down, fallback answers" and "no router key". No plugin file names a product model |
| EK-08 | Skills `dataset` and `eval-run` exist. `eval-run` takes `PAIR` or `MODEL`. No skill edits labels or thresholds or freezes the test split |
| TB-01 | Agents `orchestrator` (sonnet), `designer` (opus), `worker` (sonnet), `collector` (haiku) set `model:` in front matter. `collector` has no Write or Edit tool |
| TB-02 | Each agent gets a task card of 40 lines or less with paths, not content. Each agent returns JSON of 30 lines or less. Long output goes to a file |
| TB-03 | `workflows/deliver.js` runs 4 steps per phase: design, implement, verify, push. Code decides pass or fail from exit codes |
| TB-04 | A task gets at most 2 fix rounds, then goes to `BLOCKED.md`, and the run goes on. A follow-up needs a failed acceptance command. No eval runs in the loop |
| TB-05 | Push runs the secrets scan, the PII scan and the case-word lint first. A failure stops the push. One commit per phase in the git user's name, with no attribution line. Push needs `push: true` and a remote |
| TB-06 | The workflow asks the owner only for a failed push, a licence change or a red-line conflict. State lives in `TASKS.md` and the design cards |
| TB-07 | Skill `team-run`: solo mode is the default (one session, tasks in order, then the gate). Team mode runs only on request |
| TB-08 | Each agent and skill has an eval case. `claude plugin validate` exits 0 for both plugins |

## Interfaces

- `Selection(pair: int | None, default: str, fallback: str | None)` in `selection.py`. `load_selection(models, pair, model)` raises `EvalError`; `run` maps it to exit 2.
- `deliver.js` keeps its decision rules in pure functions: `verdict(exitCodes)`, `nextRound(task)`, `cardFits(text)`. `deliver.test.mjs` tests them with `node --test`. Each test name starts with its requirement ID.
- Load the `workflow-authoring` skill before you write `deliver.js`.

## Tasks

| Task | Files | Acceptance |
|---|---|---|
| KIT-T1 eval port | `plugins/eval-kit/.claude-plugin/plugin.json`, `src/devkit_evals/*.py` with tests, `README.md` | `PYTHONPATH=plugins/eval-kit/src uv run pytest plugins/eval-kit -q`; `uv run python -m devkit_lints.lint_tests --root plugins/eval-kit`; `uv run python -m devkit_lints.lint_code --root plugins/eval-kit` |
| KIT-T2 pairs and skills | `selection.py`, `run.py`, `report.py`, `calls.py`, `test_selection.py`, `tests/fixtures/pairs/models.yaml`, `skills/dataset/`, `skills/eval-run/`, evals | `PYTHONPATH=plugins/eval-kit/src uv run pytest plugins/eval-kit -q -k "pair or selection or router_key"`; `uv run python -m devkit_lints.skill_lint --root plugins/eval-kit`; `claude plugin validate plugins/eval-kit` |
| KIT-T3 team agents and skill | `plugins/team-build/.claude-plugin/plugin.json`, `agents/*.md` (4), `skills/team-run/`, `README.md`, evals | `uv run python -m devkit_lints.skill_lint --root plugins/team-build`; `grep -q '^model: haiku' plugins/team-build/agents/collector.md`; `claude plugin validate plugins/team-build` |
| KIT-T4 workflow | `workflows/deliver.js`, `workflows/deliver.test.mjs` | `node --check plugins/team-build/workflows/deliver.js`; `node --test plugins/team-build/workflows/` |

## Gate

`PYTHONPATH=plugins/eval-kit/src uv run pytest plugins/eval-kit -q`; `MYPYPATH=plugins/eval-kit/src uv run mypy plugins/eval-kit/src`; `uv run ruff check plugins/eval-kit`; `node --test plugins/team-build/workflows/`; for `P` in `plugins/eval-kit` and `plugins/team-build`: `uv run python -m devkit_lints.skill_lint --root P`, `lint_style`, `lint_code`, `lint_tests` with `--root P`, `claude plugin validate P`; `! grep -rnIiwE 'referral-check|ticket-radar|refcheck|caseshared|cgm|acme|rehearsal|[RT]-M[0-9]+' plugins/eval-kit plugins/team-build`.

## Integrate step adds

- `pyproject.toml`: hatch package `plugins/eval-kit/src/devkit_evals`; `plugins/eval-kit/src` in pytest `pythonpath` and mypy `mypy_path`; `devkit_evals` in ruff `known-first-party`; script `devkit-eval = "devkit_evals.run:main"`.
- `Makefile`: `node --test plugins/team-build/workflows/` inside `test`.
- `marketplace.json`: entries for `eval-kit` and `team-build`.
