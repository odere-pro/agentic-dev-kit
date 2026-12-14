---
description: "Design card: the engine gets 4 severities, a router and 12 document modules."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: reg-check

Bottom line: the engine gets 4 severities, a router and 12 document modules. Code finds each violation. A person answers each review rule. Stream folder: `plugins/reg-check`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| RC-01 | `Rule` has `severity` (critical, high, medium, low), `why`, `fix`, `human`. A code rule without `why` and `fix` raises `ValueError` at import. `Status` adds `WARN` |
| RC-02 | critical or high gives `FAIL` and exit 1. medium or low gives `WARN`, exit 0, and a `human:` line. Check functions stay unchanged: `run_rules` maps the status |
| RC-03 | Each finding prints `file:line: ID severity what`, then `why:` (document and article) and `fix:` (one action) |
| RC-04 | An open review rule is `REVIEW`, exit 0. With `--strict`, one `REVIEW` gives exit 1. `ANSWERED` never fails |
| RC-05 | The last line says "no violations found by these N checks". No output or skill says "compliant" |
| RC-06 | `rules/` is a package: one module per document, `REGISTRY` in `__init__.py`, 12 documents. Old rule IDs stay |
| RC-07 | `regulation-profile.yaml` (`[regcheck] profile`) has closed fields (pydantic, `extra="forbid"`). Each field is `{value, evidence: file:line}`. No evidence counts as `unknown` |
| RC-08 | `router.py` holds one decision table: document, mark (`applies`, `limited`, `not now`, `if scope changes`), reason. `unknown` in a field that a row reads gives `applies` |
| RC-09 | `route --app A [--profile P]` prints the table and a proposed `regulations.yaml`. Exit 1 when an `applies` document is not declared. It never removes a declared document. Exit 2 on a bad profile, with the field name |
| RC-10 | A cloud fallback marks the row "gdpr Art 28, 44" `applies`. A local-only profile marks it `limited` |
| RC-11 | Each new document has the code rules below, each with a fixture test that passes and one that fails |
| RC-12 | Pair rules read `pairs:` in `models.yaml` and check both models of each pair |
| RC-13 | `skills.py` renders the 12 document skills and the document table of `reg-router`. Drift gives exit 1 |
| RC-14 | Skills `compliance-review`, `reg-review`, `reg-router` and agent `compliance-officer` exist, each with an eval case |
| RC-15 | `drift --app A` marks an answer `STALE` when its cited file or line is gone, or when the optional line hash changed |

## New code rules (critical and high)

| Document | Rules |
|---|---|
| hslf-fs | HSLF-01 audit code writes each `[regcheck] audit_fields` name; HSLF-02 the audit call sits in a `finally` block (AST); HSLF-03 the fields include the model that answered |
| osl | OSL-01 no content in traces (reuse `no_content_in_traces`); OSL-02 no f-string with a variable in a `raise` message (AST) |
| iec-62304 | IEC62304-01 both models of each pair have a fixed `id` tag, not `latest`; IEC62304-02 a lock file exists; IEC62304-03 prompt files carry `@vN` |
| iso-14971 | ISO14971-01 each row of `[regcheck] hazards` has a control and a test; ISO14971-02 each named test exists |
| iec-62366 | IEC62366-01 `[regcheck] output_schema` has `evidence` and `source` fields; IEC62366-02 no "approved" or "compliant" string in app code |
| owasp-llm | OWASP-01 no `tools=`, `functions=` or `tool_choice=` in a call (AST); OWASP-02 the schema sets `extra="forbid"`; OWASP-03 one eval case has tag `injection`; OWASP-04 no key-shaped string in a prompt file |
| gdpr pairs | GDPR-10 a non-local fallback route has `zdr: true` and `data_collection: deny`; GDPR-11 both routes of each pair are on `allowed_hosts` |

Pair shape (eval-kit reads the same): `pairs: [{default: <ref>, fallback: <ref>}]`, numbered from 1. `models.<ref>` has `route` and `id`. `routes.<name>` has `base_url`, optional `key_env`, and `provider: {zdr, data_collection}`.

Medium and low rules of the new documents are review rules in version 1. Each skill keeps "Confirm with QA/RA". OWASP text carries its attribution line. IEC and ISO text is a paraphrase with clause numbers. New AST checks go to `checks_ast.py`. Each module stays at 300 lines or less.

## Tasks

| Task | Files | Acceptance |
|---|---|---|
| RC-T1 severity and split | `core.py`, `__main__.py`, `rules/` (6 modules), `test_severity.py`, `test_regcheck.py`; fix ST-01 in `evals/reg-mdr-catches-advice/graders/verdict.md` | `uv run pytest plugins/reg-check -q -k "severity or strict or registry"`; `uv run python -m devkit_regcheck.skills`; `uv run python -m devkit_lints.lint_style --root plugins/reg-check` |
| RC-T2 6 documents and pairs | `rules/{hslf_fs,osl,iec_62304,iso_14971,iec_62366,owasp_llm}.py`, `pairs.py`, `checks_ast.py`, `config.py` keys, `skills.py` META, 6 skill folders with `references/rules.md`, 6 trigger evals, demo fixture | `uv run pytest plugins/reg-check -q -k "hslf or osl or iec or iso or owasp or pair"`; `uv run python -m devkit_regcheck.skills`; `uv run python -m devkit_lints.skill_lint --root plugins/reg-check` |
| RC-T3 router | `profile.py`, `router.py`, `__main__.py` (`route`), `router.md.tmpl`, `skills/reg-router/`, `tests/fixtures/profiles/`, demo profile | `uv run pytest plugins/reg-check -q -k "route or profile"`; `uv run python -m devkit_regcheck route --root plugins/reg-check/tests/fixtures/demo --app app` |
| RC-T4 job skills and agent | `drift.py`, `__main__.py` (`drift`), `skills/compliance-review/`, `skills/reg-review/`, `agents/compliance-officer.md`, `plugin.json` (agents, 0.3.0), `README.md`, evals | `uv run pytest plugins/reg-check -q -k drift`; `uv run python -m devkit_lints.skill_lint --root plugins/reg-check`; `claude plugin validate plugins/reg-check` |

## Gate

`uv run pytest plugins/reg-check -q`; `uv run ruff check plugins/reg-check`; `uv run mypy plugins/reg-check/src`; `uv run python -m devkit_regcheck.skills`; `uv run python -m devkit_lints.skill_lint --root plugins/reg-check`; `uv run python -m devkit_lints.lint_style --root plugins/reg-check`; `uv run python -m devkit_lints.lint_code --root plugins/reg-check`; `uv run python -m devkit_lints.lint_tests --root plugins/reg-check`; `! grep -rnIiwE 'referral-check|ticket-radar|refcheck|caseshared|cgm|acme|rehearsal|[RT]-M[0-9]+' plugins/reg-check`.

## Integrate step adds

- `marketplace.json`: the reg-check description names 12 documents, the router and severity.
- `Makefile`: `route` target (`$(UV) python -m devkit_regcheck route --app $(APP)`).
- `pyproject.toml`: no change.

Out of this card: `ai_inventory.py` and `import_rules` wait for the harness build.
