---
description: "The task file of the delivery runs of this repo."
tags: [plan, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Delivery tasks

Each task has the status "open" or "done". Run the acceptance commands from the repo root. A task is done when all its commands exit with code 0.

## Stream: reg-check

| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| RC-T1 | Severity engine (RC-01..RC-06): Rule gets severity, why, fix and human fields. Add the WARN status, FAIL and WARN output lines, and `--strict`. Split `rules/` into 6 document modules. | `plugins/reg-check/src/devkit_regcheck/core.py`; `__main__.py`; `rules/__init__.py`; `rules/gdpr.py`; `rules/pdl.py`; `rules/mdr.py`; `rules/ai_act.py`; `rules/ehds.py`; `rules/nis2.py`; `rules.py` (delete); `skills.py`; `skill.md.tmpl`; `test_severity.py`; `test_regcheck.py`; `plugins/reg-check/skills/*/SKILL.md` (re-render); `plugins/reg-check/evals/reg-mdr-catches-advice/graders/verdict.md` | `uv run pytest plugins/reg-check -q -k "severity or strict or registry"`; `uv run python -m devkit_regcheck.skills`; `uv run python -m devkit_lints.lint_style --root plugins/reg-check` | done |
| RC-T2 | Six new documents and model-pair rules (RC-11..RC-13): hslf-fs, osl, iec-62304, iso-14971, iec-62366, owasp-llm, GDPR-10, GDPR-11 and `pairs.py`. | `plugins/reg-check/src/devkit_regcheck/rules/hslf_fs.py`; `osl.py`; `iec_62304.py`; `iso_14971.py`; `iec_62366.py`; `owasp_llm.py`; `gdpr.py`; `pairs.py`; `checks_ast.py`; `config.py`; `skills.py`; `test_new_documents.py`; `test_pairs.py`; `plugins/reg-check/skills/{hslf-fs,osl,iec-62304,iso-14971,iec-62366,owasp-llm}/SKILL.md`; same folders `references/rules.md`; `plugins/reg-check/evals/reg-{hslf-fs,osl,iec-62304,iso-14971,iec-62366,owasp-llm}-trigger/`; `plugins/reg-check/tests/fixtures/demo/` (models.yaml pairs, hazards, schema, lock file) | `uv run pytest plugins/reg-check -q -k "hslf or osl or iec or iso or owasp or pair"`; `uv run python -m devkit_regcheck.skills`; `uv run python -m devkit_lints.skill_lint --root plugins/reg-check` | done |
| RC-T3 | Router (RC-07..RC-10, RC-13): closed `regulation-profile.yaml`, decision table in `router.py`, `route` subcommand with `--profile`, and the reg-router skill rendered by `skills.py`. | `plugins/reg-check/src/devkit_regcheck/profile.py`; `router.py`; `__main__.py`; `config.py`; `router.md.tmpl`; `skills.py`; `test_router.py`; `test_profile.py`; `plugins/reg-check/skills/reg-router/SKILL.md`; `plugins/reg-check/evals/reg-router-trigger/`; `plugins/reg-check/tests/fixtures/profiles/`; `plugins/reg-check/tests/fixtures/demo/app/spec/regulation-profile.yaml` | `uv run pytest plugins/reg-check -q -k "route or profile"`; `uv run python -m devkit_regcheck route --root plugins/reg-check/tests/fixtures/demo --app app`; `uv run python -m devkit_regcheck.skills` | done |
| RC-T4 | Job skills and agent (RC-14, RC-15): `drift` subcommand, compliance-review and reg-review skills, compliance-officer agent, manifest and README. | `plugins/reg-check/src/devkit_regcheck/drift.py`; `__main__.py`; `test_drift.py`; `plugins/reg-check/skills/compliance-review/SKILL.md`; `plugins/reg-check/skills/reg-review/SKILL.md`; `plugins/reg-check/agents/compliance-officer.md`; `plugins/reg-check/.claude-plugin/plugin.json`; `plugins/reg-check/README.md`; `plugins/reg-check/evals/{compliance-review,reg-review,compliance-officer}-trigger/` | `uv run pytest plugins/reg-check -q -k drift`; `uv run python -m devkit_lints.skill_lint --root plugins/reg-check`; `claude plugin validate plugins/reg-check` | done |

## Stream: house-rules

| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| HR-T1 | STE import (HR-01..HR-03): `ste_import` unwraps backtick-wrapped source lines. Add `references/rules.md` and 8 vocabulary files. Fix the existing ST-01 fault. | `plugins/house-rules/src/devkit_lints/ste_import.py`; `test_ste_import.py`; `plugins/house-rules/tests/fixtures/ste/wrapped.md`; `plugins/house-rules/skills/ste/references/rules.md`; `plugins/house-rules/skills/ste/references/vocabulary-1-system-design-and-architecture.md` to `vocabulary-8-ai-and-agentic-development.md`; `plugins/house-rules/evals/code-over-model/graders/verdict.md` | `uv run pytest plugins/house-rules -q -k ste_import`; `uv run python -m devkit_lints.ste_import --check plugins/house-rules/skills/ste/references`; `test $(ls plugins/house-rules/skills/ste/references/vocabulary-*.md \| wc -l) -eq 8` | done |
| HR-T2 | `ste_check` with 6 finding types, and `[lints] ste_level` 0, 1 and 2 in `lint_style` (HR-04..HR-07). | `plugins/house-rules/src/devkit_lints/ste_rules.py`; `ste_check.py`; `lint_style.py`; `test_ste_check.py`; `test_ste_level.py`; `plugins/house-rules/tests/fixtures/ste/faults.md`; `plugins/house-rules/tests/fixtures/ste/clean.md` | `uv run pytest plugins/house-rules -q -k "ste_check or ste_level"`; `uv run python -m devkit_lints.ste_check plugins/house-rules/tests/fixtures/ste/clean.md --profile design-proposal` | done |
| HR-T3 | The ste skill (HR-08): 3 modes, 14 profiles equal to `ste_rules.PROFILES`, vocabulary routing of at most 3 files, a checker step and a report. | `plugins/house-rules/skills/ste/SKILL.md`; `plugins/house-rules/src/devkit_lints/test_ste_skill.py`; `plugins/house-rules/evals/ste-trigger/`; `plugins/house-rules/evals/ste-audit/` | `uv run pytest plugins/house-rules -q -k ste_skill`; `uv run python -m devkit_lints.skill_lint --root plugins/house-rules` | done |
| HR-T4 | Generic skills build-step and verify, and agents reviewer and tester (HR-09..HR-12). | `plugins/house-rules/skills/build-step/SKILL.md`; `plugins/house-rules/skills/verify/SKILL.md`; `plugins/house-rules/agents/reviewer.md`; `plugins/house-rules/agents/tester.md`; `plugins/house-rules/.claude-plugin/plugin.json`; `plugins/house-rules/README.md`; `plugins/house-rules/evals/{build-step,verify,reviewer,tester}-trigger/` | `uv run python -m devkit_lints.skill_lint --root plugins/house-rules`; `claude plugin validate plugins/house-rules`; `! grep -rnIiwE 'referral-check\|ticket-radar\|refcheck\|caseshared\|cgm\|acme\|rehearsal\|[RT]-M[0-9]+' plugins/house-rules` | done |

## Stream: kits

| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| KIT-T1 | Port the eval package as `devkit_evals` with its tests and the eval-kit manifest (EK-01). | `plugins/eval-kit/.claude-plugin/plugin.json`; `plugins/eval-kit/README.md`; `plugins/eval-kit/src/devkit_evals/__init__.py`; `{cases,labels,metrics,report,runner,calls,cost,run}.py`; `test_{cost,count,labels,metrics,runner}.py` | `PYTHONPATH=plugins/eval-kit/src uv run pytest plugins/eval-kit -q`; `uv run python -m devkit_lints.lint_tests --root plugins/eval-kit`; `uv run python -m devkit_lints.lint_code --root plugins/eval-kit` | done |
| KIT-T2 | PAIR or MODEL selection, `RESULTS.pair-<n>.md`, answering model per row, router key exit code 2, and the dataset and eval-run skills (EK-02..EK-08). | `plugins/eval-kit/src/devkit_evals/selection.py`; `run.py`; `runner.py`; `report.py`; `calls.py`; `test_selection.py`; `plugins/eval-kit/tests/fixtures/pairs/models.yaml`; `plugins/eval-kit/skills/dataset/SKILL.md`; `plugins/eval-kit/skills/eval-run/SKILL.md`; `plugins/eval-kit/evals/{dataset,eval-run}-trigger/` | `PYTHONPATH=plugins/eval-kit/src uv run pytest plugins/eval-kit -q -k "pair or selection or router_key"`; `uv run python -m devkit_lints.skill_lint --root plugins/eval-kit`; `claude plugin validate plugins/eval-kit` | done |
| KIT-T3 | team-build manifest, agents orchestrator, designer, worker and collector with models, and the team-run skill with a solo default (TB-01, TB-02, TB-07, TB-08). | `plugins/team-build/.claude-plugin/plugin.json`; `plugins/team-build/agents/orchestrator.md`; `designer.md`; `worker.md`; `collector.md`; `plugins/team-build/skills/team-run/SKILL.md`; `plugins/team-build/README.md`; `plugins/team-build/evals/{orchestrator,designer,worker,collector,team-run}-trigger/` | `uv run python -m devkit_lints.skill_lint --root plugins/team-build`; `grep -q '^model: haiku' plugins/team-build/agents/collector.md`; `grep -q '^model: opus' plugins/team-build/agents/designer.md`; `claude plugin validate plugins/team-build` | done |
| KIT-T4 | Workflow `deliver.js`: 4 steps per phase, verdicts from exit codes, 2 fix rounds then `BLOCKED.md`, and a guarded push (TB-03..TB-06). | `plugins/team-build/workflows/deliver.js`; `plugins/team-build/workflows/deliver.test.mjs` | `node --check plugins/team-build/workflows/deliver.js`; `node --test plugins/team-build/workflows/` | done |

## Held items

The tasks are done. The integrate gate is held. The review verdict is FAIL. `make check` exits 0, but the router gate fails. Fix these four items before release.

| id | area | defect | fix | status |
|---|---|---|---|---|
| HELD-1 | router ehds | `router.py:110` marks `applies`. The map (`08-regulation-map.md:35`) says `limited`. A feature inside an EHR is not the EHR system. | Return `limited` when `inside_ehr` is true and `medical_purpose` is false. Add a req-marked test with `out/proof/profile.yaml`. | in run 2 |
| HELD-2 | router nis2 | `router.py:111-116` marks `applies`. The map (`08-regulation-map.md:36`) says `limited`. `essential_supplier` alone cannot show an early incident signal. | Return `limited` for an essential supplier. Return `applies` only when a new closed field, such as `incident_signal`, is true. Add the field to `profile.py` and `references/profile.md`. Add one test for each mark. | in run 2 |
| HELD-3 | router iec-62366 | `router.py:121` marks `if scope changes`. The map (`08-regulation-map.md:40`) says `applies`. Automation bias is a use error for clinicians. | Read `user_type`. Return `applies` for a clinician. Otherwise use scope-guard. Add a test. | in run 2 |
| HELD-4 | reg-check | GDPR-06, AIA-05 and NIS2-03 give a false FAIL ("No module named caseshared"). `checks.py:185-189` imports the target loader in the dev-kit interpreter. | Import the loader with the target's src paths or its uv project. If the import still fails, report ERROR "loader not importable" with exit code 2. Add a test. | in run 2 |

Other open points:

- The repo has one commit. Use `git show --stat HEAD` for the stat.
- `make check` warns about ICON_MISSING and a missing install line in `plugins/team-build/README.md`.
- 16 files under `plugins/reg-check/skills` changed after `skills-render`. Commit them or explain them.
- The integrate step must add the Makefile `route` target, the pyproject package paths for eval-kit and the marketplace entries.
- `deliver.js` has not run under the real Workflow runtime. Check whether its top-level export needs a bare `return`.
- The router proof route exits 1 for "missing: hslf-fs, osl, owasp-llm". The map expects this. It is not a dev-kit defect.

## Run 2

Run 2 verdict: FAIL on the router criterion only. All six streams are built. `make check` exits 0 and every plugin validates. Nothing is committed.

| key | card path | status |
|---|---|---|
| reg-check | `docs/delivery/design/run2-reg-check.md` | built, acceptance green, 178 tests pass |
| house-rules | `docs/delivery/design/run2-house-rules.md` | built, acceptance green, 1 gate failure (see below) |
| work-log | `docs/delivery/design/run2-work-log.md` | built, acceptance green, 76 tests pass |
| gateway-guard | `docs/delivery/design/run2-gateway-guard.md` | built, acceptance green |
| eval-kit | `docs/delivery/design/run2-eval-kit.md` | built, acceptance green |
| team-build | `docs/delivery/design/run2-team-build.md` | built, acceptance green |

### Gate failure

- `uv run pytest plugins/house-rules -q`: 208 passed, 1 failed. The failing test is `test_lint_style.py::test_real_repo_is_clean`. It reports hits in Markdown of other streams, mainly the gateway-guard README and design card. Fix the Markdown in gateway-guard.

### Blocking (verdict)

1. The router match is not proven in run 2. `route` exits 2 with "unknown app referral-check". The case study has `regkit.toml` and no `devkit.toml`. This is switch work. The owner adds `devkit.toml` with `[project] apps` to the case study. Then the route runs again on a scratch copy.
2. Run-1 `out/proof/route.txt` gives iec-62366 "if scope changes". The Referral column in `08-regulation-map.md:38` has a full mark (automation bias is a use error). Run 2 changed the router in `_usability`. Prove it with the route run.
3. Run-1 route gives ehds and nis2 "applies". The Referral column has a half mark (`08-regulation-map.md:34-35`). Run 2 added `_ehds` and `_nis2` deciders and the `incident_signal` flag. Prove it with the route run.

### Held items

| item | state |
|---|---|
| HELD-1 to HELD-3 | built in `router.py` (`_ehds`, `_nis2`, `_usability`); tests in `test_held.py`; proof waits on the route run |
| HELD-4 and ERROR | built: `loader.py`, status ERROR, exit 2 before FAIL and REVIEW |
| Chains | built: `chains.py` replaces `pairs.py`; eval-kit reads `chains` and run-1 `pairs:` |

### Non-blocking

- `plugins/work-log` has no icon (ICON_MISSING warning).
- The validator reports hosts reached by hooks (2) and skills (1) that `plugin.json` does not declare under `network.hosts`.
- Rename `test_threshold_from_regkit_toml_changes_the_exit_code` in `plugins/house-rules/src/devkit_lints/test_mutation.py:54`. The test writes `devkit.toml`.
- `docs/delivery/BLOCKED.md` says "None". Record the owner step: add `devkit.toml` to the case study.
- team-build: `workflows/package.json` "main" now points to `all.test.mjs`. Integrate keeps this.

## Run 5: skill steps in code

The plan of this run moves skill steps into tested code, adds evals that grade output and fixes the install path. The orchestrator hands one task to one agent. A task is done when each acceptance command exits with code 0. The gate `make check` runs after each wave.

| id | title | plugin | acceptance commands | status |
|---|---|---|---|---|
| R5-K1 | Layout rule for skill folders, and docs, references and examples in each skill | all | `make skills-lint` | done |
| R5-M1 | Each plugin runs alone from its own `src` folder. ADR 0004 records the choice | all | `make lint-imports`; `make type`; `make test` | done |
| R5-S1 | Command `devkit_lints.verify`: map changed files to checks, run them, print the report | house-rules | `uv run pytest plugins/house-rules -q -k verify`; `make skills-lint` | done |
| R5-S2 | Command `devkit_regcheck review`: route, all documents and drift in one report | reg-check | `uv run pytest plugins/reg-check -q -k review`; `make skills-lint` | done |
| R5-S3 | `route` checks that each evidence line exists. Command `devkit_regcheck answer` writes an answer row with a hash | reg-check | `uv run pytest plugins/reg-check -q -k "evidence or answer"`; `make skills-lint` | done |
| R5-S4 | Command `devkit_privacy.check`: the 4 privacy steps in one table | pii-guard | `uv run pytest plugins/pii-guard -q -k check`; `make skills-lint` | done |
| R5-S5 | `slice_check --plan` checks a plan file and `--budget` prints the budget. `build-step` reads the red and green proof from the record | house-rules | `uv run pytest plugins/house-rules -q -k "slice or red_green"`; `make skills-lint` | done |
| R5-S6 | `ste_check --suggest` gives the profile and the vocabularies. `ste_commit --amend-check` runs the amend checks | house-rules | `uv run pytest plugins/house-rules -q -k ste`; `make skills-lint` | done |
| R5-S7 | Package `devkit_tasks` for solo mode: `next`, `done`, `block` and `changed` | team-build | `uv run pytest plugins/team-build -q`; `make lint-structure`; `make skills-lint` | done |
| R5-B1 | One eval case that grades output for each skill that has only a trigger case. Negative cases for the regulation skills. `skill_lint` needs one case without the tag `trigger` | all | `make skills-lint`; `uv run pytest plugins/house-rules -q -k skill_lint` | done |
| R5-B2 | `eval_table --record` adds one row for each eval run to the eval page of the plugin | house-rules | `uv run pytest plugins/house-rules -q -k eval_table` | done |
| R5-C1 | Each skill names the plugin form of its command. `skill_lint` checks it. The README drops the install step | all | `make skills-lint`; `make lint-style` | done |
| R5-C2 | `skill_lint` compares each description in `marketplace.json` with `plugin.json`. The README has no stale version | all | `make skills-lint` | done |
| R5-C3 | A missing `gitleaks` prints a WARN line. A Makefile part for a project that uses the kit | all | `make secrets`; `make lint-links` | done |

### Run 5 review

A read-only review found 10 defects after the third wave. None was high. Three fix rounds fixed each defect test first. `make check` exits 0 after the fix rounds.

Open items:

- No new eval case ran against a model. The cases are not proven until a paid run.
- The 10 regulation skills in `[skills] trigger_only` have only trigger cases.
- In `reg-review-behaviour`, a shell write to the answers file has no grader.
- The owner decides if `reg-check` and `work-log` keep the `pii-guard` plugin dependency.
