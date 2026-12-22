---
description: "The marketplace of seven plugins and two agent teams for work with AI coding agents."
tags: [readme, root]
timestamp: 2026-12-08T00:26:40Z
---

# agentic-dev-kit

A Claude Code marketplace with seven plugins for work with AI coding agents and two agent teams. Add the marketplace, then install the plugins you need.

## Plugins

| Plugin | What it gives |
|---|---|
| `pii-guard` | Four hooks stop personal data before the model sees it. A scan reports counts and places, never values. Skill: `check-privacy`. |
| `reg-check` | 12 regulation documents, each a skill with a code checker. A router picks the documents. Model chains and an AI inventory. Skills: `reg-router`, `compliance-review`, `reg-review`. Agent: `compliance-officer`. |
| `house-rules` | Standing rules at session start, and lints for code, tests and Markdown. A slice check, an evidence page, test intent and mutation. Skills: `ste`, `build-step`, `slice-plan`, `verify`. Agents: `reviewer`, `tester`. |
| `gateway-guard` | Two hooks block a model call that skips the gateway: provider imports, HTTP clients and hosts off the allowlist. |
| `eval-kit` | Runs an eval set against one model or one model chain. Writes counts, intervals and every miss. Skills: `dataset`, `eval-run`. |
| `team-build` | Two teams and a solo mode. Skill: `team-run` works a task file until no task is open. |
| `storybook-kit` | Seven skills for a Storybook: `storybook-config`, `storybook-stories`, `storybook-test`, `storybook-debug`, `storybook-audit`, `storybook-migrate`, `storybook-extend`. Three commands read the facts of a project, rank faults and check the sources. |

## Teams

`team-build` holds 2 teams. A deliver request runs the delivery team by default. Set `mode = "solo"` in the `[team]` table of `devkit.toml` to opt out.

| Team | Members | Script |
|---|---|---|
| Delivery team | `orchestrator`, `designer`, `worker`, `collector` | `workflows/deliver.js` |
| Role team | `product-manager`, `engineering-manager`, `developer`, `document-author`, `qa`, `privacy-officer` | `workflows/team-build.js` |

The role team needs a `PROFILE.md` of your project. The template is `skills/team-run/references/PROFILE.md`.

## Install

```bash
claude plugin marketplace add odere-pro/agentic-dev-kit
claude plugin install pii-guard@agentic-dev-kit --scope project
claude plugin install reg-check@agentic-dev-kit --scope project
claude plugin install house-rules@agentic-dev-kit --scope project
claude plugin install gateway-guard@agentic-dev-kit --scope project
claude plugin install eval-kit@agentic-dev-kit --scope project
claude plugin install team-build@agentic-dev-kit --scope project
claude plugin install storybook-kit@agentic-dev-kit --scope project
```

`reg-check` needs `pii-guard`. The plugin code uses the Python standard library only. It runs from the plugin folder with `python3` 3.11 or later and needs no install. Run `uv sync` only for work on this repository.

A project that uses the kit has no Makefile for the optional make targets that the skills name. Add the file `docs/devkit.mk` with an `include` line in the project Makefile. It holds one target for each of them.

## Make a skill

Each skill of the marketplace has the same shape. To add a skill, or to bring an old skill up to the standard, use the project skill [`skill-new`](.claude/skills/skill-new/README.md). `make skill-standard` reports each skill that is not at the standard.

## Settings

Put a `devkit.toml` in the project root. The tools read it. A missing file gives the defaults.

| Table | Key | Default | Meaning |
|---|---|---|---|
| `[project]` | `apps` | `[]` | App folders that the checks visit |
| `[lints]` | `skip` | `[]` | Folders that the lints skip |
| `[lints]` | `ste_level` | `0` | 0 gives sentence and layout rules. 1 adds the STE word rules. 2 adds the "do not use" words of `ste_vocab`, and needs at least one vocabulary |
| `[lints]` | `ste_glossary` | `[]` | Abbreviations that need no definition at level 1 and above |
| `[lints]` | `ste_vocab` | `[]` | Numbers of the vocabulary files that the STE check loads |
| `[lints]` | `ste_keep` | `[]` | Words that keep their meaning in the project. The STE check gives no "do not use" finding for them. Run level 2 once, and add each domain word that the vocabulary marks wrongly, such as `lab` for a lab test |
| `[lints]` | `drift_skip` | `[]` | `fnmatch` patterns of the dated records that `lint_drift` skips. A record tells what happened and does not change |
| `[hooks]` | `python_fix`, `stop_check` | `false`, `false` | Turn on the ruff fix after an edit and the ruff check at Stop |
| `[hooks]` | `fix_exclude` | `[]` | `fnmatch` patterns of paths that both hooks skip |
| `[commit]` | `types`, `scope_required`, `subject_words` | common types, `false`, `20` | Header shape that `commit_lint` accepts. `0` words turns the word check off |
| `[commit]` | `forbid_trailers`, `identity_email` | `[]`, empty | Trailer keys that a message must not have (`*` for all), and the email of every commit in a range |
| `[lints]` | `max_module_lines`, `max_complexity`, `size_tests` | `300`, `10`, `false` | Limits of `lint_size`, and whether test modules count |
| `[lints]` | `code_comments` | `ban` | `ban` makes each comment and each docstring a `lint_code` finding. `allow` turns `lint_code` off |
| `[structure]` | `roots` | `["src"]` | Glob patterns of the feature roots. Each folder directly under a root is a feature folder |
| `[structure]` | `fixed` | `[]` | Folders that need an `AGENTS.md`, such as `"."`, `docs` or `scripts` |
| `[structure]` | `tests` | `folder` | Where the tests of a feature sit: `folder` (`<feature>/tests/test_*.py`), `beside` (any `test_*.py` in the feature) or `off` |
| `[lints]` | `link_checks` | `links`, `fences`, `commands`, `paths` | Checks that `lint_links` runs on each Markdown file |
| `[privacy]` | `allowed_dirs` | `data/synthetic`, `tests/fixtures` | Folders where PII-shaped text is allowed |
| `[privacy]` | `allowed_paths` | `[]` | Glob patterns of project paths where PII-shaped text is allowed, such as `uv.lock` or `tests/cassettes/*`. A `*` also matches `/` |
| `[privacy]` | `allowlist` | `.pii-allowlist` | File with strings that the scan ignores |
| `[privacy]` | `kinds` | `pnr`, `email`, `phone`, `iban`, `card`, `account` | PII kinds that the hooks and the scan stop |
| `[regcheck]` | `regulations`, `requirements`, `readme`, `profile`, `answers` | `{app}/spec/...` | Paths of the app files. `{app}` is the app folder |
| `[regcheck]` | `app_src`, `eval_dir`, `code_dirs`, `secret_dirs` | `{app}/src`, `{app}/eval` | Where the checker reads code |
| `[regcheck]` | `gateway_factory`, `gateway_client`, `tracing`, `audit`, `models`, `models_loader` | empty | Paths of the model gateway files |
| `[regcheck]` | `allowed_hosts` | local and example hosts | Hosts that a route may name |
| `[regcheck]` | `audit_fields`, `audit_call` | `[]`, `AuditWriter` | Fields that the audit code writes, and its call name |
| `[regcheck]` | `lock_file`, `output_schema`, `hazards` | empty | Files and rows for the device-standard rules |
| `[regcheck]` | `loader_paths`, `ai_inventory`, `gateway_call` | `[]`, `docs/ai-inventory.md`, `gateway.run` | Import paths of the models loader, the AI inventory file and the gateway call name |
| `[imports]` | `provider_pattern`, `models_allowlist`, `http_client_pattern`, `http_call_pattern`, `http_client_exempt_paths` | common SDKs and clients | Patterns of the gateway guard |
| `[slice]` | `lines`, `ids` | `300`, `1` | Production lines and requirement IDs that one slice can hold |
| `[verify]` | `python`, `test`, `markdown`, `skill`, `data`, `full` | lints of `house-rules`, no `full` | Commands that `verify` runs for each kind of changed file. `full` is the full gate. Set the project test command in `python` and `full` |
| `[evidence]` | `page`, `verdict`, `red_green`, `intent` | `out/evidence.md`, ... | Output paths of the evidence page |
| `[evidence]` | `acceptance` | `{app}/spec/acceptance.yaml` | The acceptance file that `test-intent` reads. `{app}` is the app folder |
| `[mutation]` | `threshold`, `target`, `report`, `stage`, `stage_files` | `80`, `90`, ... | Mutation score that fails, and the score you aim for |
| `[team]` | `mode` | `team` | The default mode of `team-run` for a deliver request: `team` (the delivery team), `solo` (opt out of the team agents) or `role` (opt in to the role team). The words of the owner override it |
| `[storybook]` | `rules` | `[]` | Files with the Storybook rules of the project. The skills of `storybook-kit` read them first, and they win |

An unknown key in `[regcheck]` gives an error. The kit reads `devkit.toml` only.

## Severity model

Each rule has one of 4 severities. The checker maps them to a status.

| Severity | Status | Exit code |
|---|---|---|
| critical, high | `FAIL` | 1 |
| medium, low | `WARN` | 0 |
| review rule, open | `REVIEW` | 0, or 1 with `--strict` |
| review rule, answered | `ANSWERED` | 0 |

Each finding prints `file:line`, the rule ID, the severity, `why:` and `fix:`. The last line says how many checks found no violation. No output says "compliant".

## Router

Fill `regulation-profile.yaml`. Each field holds a value and a `file:line` as evidence. A field without evidence counts as `unknown`. Run:

```bash
make route APP=<app>
```

The router prints one row per document: `applies`, `limited`, `not now` or `if scope changes`. It also prints a proposed `regulations.yaml`. It exits 1 when an `applies` document is not declared. It never removes a declared document. An `unknown` field gives `applies`. The flag `incident_signal` selects NIS2.

The medical documents are MDR, IEC 62304, ISO 14971, IEC 62366, EHDS and the Swedish health documents. They apply only when the profile sets `domain: medical`. An `unknown` domain does not select them.

## Chains

A chain is an ordered list of models in `models.yaml`, under `roles.<role>.chains."<n>"`. The first model answers. A model that fails or passes its time limit hands the turn to the next one. The checker tests every member of a chain. A run-1 `pairs:` entry reads as a chain of 2 models. If every model fails, the run stops with an error.

## Make targets

| Target | Use |
|---|---|
| `make check` | The one gate before every commit |
| `make route APP=<app>` | Pick the regulation documents |
| `make ste-check FILE=<file> [PROFILE=<name>]` | STE findings for one file |
| `make ste-commits [RANGE=<range>]` | STE findings for commit messages |
| `make slice-check BASE=HEAD REPORT=1` | Size and requirement IDs of one slice |
| `make slice-check ARGS="--plan out/slice-plan.md"` | Check a slice plan file. `ARGS="--budget"` prints the budget |
| `make verify-changed` | Map the changed files to checks, run them and print the report |
| `make red-green ARGS="--req <ID>"` | The red and green lines of one requirement from the test record |
| `make ste-suggest FILE=<file>`, `make ste-amend-check` | The profile and vocabularies of a file, and the checks before an amend |
| `make privacy-check` | The 4 privacy checks in one table of counts |
| `make evidence BASE=HEAD` | Evidence page for a change |
| `make test-intent APP=<app>` | Test intent page of one app |
| `make mutate`, `make mutation APP=<app>` | Mutation score of the privacy package, and of one app. Both are slow |
| `make ai-inventory WRITE=1` | List the AI use of the repo |
| `make eval`, `make eval-chain` | Run an eval on one model or one chain. These calls cost tokens. `eval-pair` is the old name |
| `make eval-ste` | Run the evals of the `ste` skill through OpenRouter. These calls cost tokens. The record is in [ste-evals.md](plugins/house-rules/docs/ste-evals.md) |
| `make lint-sources` | Each fact of the Storybook references has a source, a version and a date |
| `make skills-render` | Rewrite the regulation skills from the rule registry |

## Limits

This kit finds violations that code can find. It is not legal advice. A pass is not proof of compliance. Confirm every result with QA/RA before you rely on it.

## Develop

```bash
make setup
make check
```

`make check` runs the lints, the type check, the tests and the plugin validation. Read [AGENTS.md](AGENTS.md) for the rules.

## Licence

MIT. See [LICENSE](LICENSE).
