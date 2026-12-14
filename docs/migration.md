---
description: "The map from each part of the older marketplace and of the project .claude folder to its new place."
tags: [runbook, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Migration

Bottom line: every part of the older marketplace and of the project `.claude` folder has one row. Each row names the new plugin and name, or says why it stays. Every row has a home. Run 2 gave each former phase H row its new plugin.

Phase H was the harness build. It added the gateway guard, the slice check, the evidence page, red-green records, test intent, mutation, approval and the AI inventory.

| Source | Kind | Name | New home | Note |
|---|---|---|---|---|
| regkit marketplace | skill | `check-privacy` | `pii-guard` `check-privacy` |  |
| regkit marketplace | hook | `prompt_pii_guard` | `pii-guard` hook `prompt_pii_guard` |  |
| regkit marketplace | hook | `pii_guard` | `pii-guard` hook `pii_guard` |  |
| regkit marketplace | hook | `read_pii_guard` | `pii-guard` hook `read_pii_guard` |  |
| regkit marketplace | hook | `output_pii_alert` | `pii-guard` hook `output_pii_alert` |  |
| regkit marketplace | hook | `session_rules` | `house-rules` hook `session_rules` |  |
| regkit marketplace | skill | `gdpr` | `reg-check` `gdpr` | Rules now carry severity, why and fix |
| regkit marketplace | skill | `pdl` | `reg-check` `pdl` | Rules now carry severity, why and fix |
| regkit marketplace | skill | `mdr` | `reg-check` `mdr` | Rules now carry severity, why and fix |
| regkit marketplace | skill | `ai-act` | `reg-check` `ai-act` | Rules now carry severity, why and fix |
| regkit marketplace | skill | `ehds` | `reg-check` `ehds` | Rules now carry severity, why and fix |
| regkit marketplace | skill | `nis2` | `reg-check` `nis2` | Rules now carry severity, why and fix |
| regkit marketplace | skill | `work-log` | removed with the `work-log` plugin on 2026-12-13 | Git history keeps the code |
| regkit marketplace | hook | `activity` | removed with the `work-log` plugin on 2026-12-13 | Git history keeps the code |
| regkit marketplace | make target | `setup` | this Makefile `setup` | Same name |
| regkit marketplace | make target | `fmt` | this Makefile `fmt` | Same name |
| regkit marketplace | make target | `lint` | this Makefile `lint` | Same name |
| regkit marketplace | make target | `type` | this Makefile `type` | Same name |
| regkit marketplace | make target | `test` | this Makefile `test` | Same name |
| regkit marketplace | make target | `lint-code` | this Makefile `lint-code` | Same name |
| regkit marketplace | make target | `lint-tests` | this Makefile `lint-tests` | Same name |
| regkit marketplace | make target | `lint-style` | this Makefile `lint-style` | Same name |
| regkit marketplace | make target | `skills-lint` | this Makefile `skills-lint` | Same name |
| regkit marketplace | make target | `pii-scan` | this Makefile `pii-scan` | Same name |
| regkit marketplace | make target | `secrets` | this Makefile `secrets` | Same name |
| regkit marketplace | make target | `validate` | this Makefile `validate` | Same name |
| regkit marketplace | make target | `skills-render` | this Makefile `skills-render` | Same name |
| regkit marketplace | make target | `check` | this Makefile `check` | Same name; `check` also runs `lint-general` |
| regkit marketplace | make target | `mutate` | this Makefile `mutate` | Same name |
| regkit marketplace | make target | `eval-plugin` | this Makefile `eval-plugin` | Same name |
| regkit marketplace | make target | `tag` | this Makefile `tag` | Same name |
| project `.claude` | agent | `orchestrator` | `team-build` `orchestrator` |  |
| project `.claude` | agent | `product-manager` | `team-build` `product-manager` | Role team |
| project `.claude` | agent | `engineering-manager` | `team-build` `engineering-manager` | Role team |
| project `.claude` | agent | `developer` | `team-build` `developer` | Role team |
| project `.claude` | agent | `document-author` | `team-build` `document-author` | Role team |
| project `.claude` | agent | `qa` | `team-build` `qa` | Role team. The `collector` serves the delivery team |
| project `.claude` | agent | `tester` | `house-rules` `tester` |  |
| project `.claude` | agent | `reviewer` | `house-rules` `reviewer` |  |
| project `.claude` | agent | `compliance-officer` | `reg-check` `compliance-officer` |  |
| project `.claude` | workflow | `team-build.js` | `team-build` `workflows/team-build.js` | Role team. The delivery team runs `workflows/deliver.js` |
| project `.claude` | workflow | `stop.js` | `team-build` `workflows/stop.mjs` | The 2-stop rule, tested against `team-build.js` |
| project `.claude` | hook | `stop_gate.py` | stays in the project | It runs the gate of that project |
| project `.claude` | hook | `post_edit_format.py` | stays in the project | It uses the formatter of that project |
| project `.claude` | hook | `command_guard.py` | `gateway-guard` hook `command_guard` | Host and key checks. The deny list of the project stays in the project |
| project `.claude` | hook | `hooklib.py` | `pii-guard` `scripts/hooklib.py` |  |
| project `.claude` | hook | `gateway_guard.py` | `gateway-guard` hook `gateway_guard` |  |
| project `.claude` | hook | `approval_guard.py` | removed with the `work-log` plugin on 2026-12-13 | Git history keeps the code |
| project `.claude` | hook | `verdict_schema.py` | `house-rules` `reviewer` verdict, read by `evidence` | The evidence page reads the verdict file |
| project `.claude` | hook test | `hooks_test.py` | moves with its hook | Stays with its hook |
| project `.claude` | hook test | `harness_test.py` | moves with its hook | Moves with the hooks of run 2 |
| project `.claude` | hook test | `subtly_wrong_rule_test.py` | moves with its hook | Moves with the hooks of run 2 |
| project `.claude` | hook test | `feature_folders_test.py` | moves with its hook | Moves with the hooks of run 2 |
| project `.claude` | hook test | `command_guard_test.py` | moves with its hook | Stays with its hook |
| project `.claude` | hook test | `gateway_guard_test.py` | `gateway-guard` `scripts/gateway_guard_test.py` |  |
| project `.claude` | hook test | `approval_guard_test.py` | removed with the `work-log` plugin on 2026-12-13 | Git history keeps the code |
| project `.claude` | hook test | `verdict_schema_test.py` | moves with its hook | Moves with the verdict check |
| project `.claude` | rule | `python.md` | stays in the project | The rule names paths of that project |
| project `.claude` | rule | `subtly-wrong.md` | stays in the project | The rule names paths of that project |
| project `.claude` | rule | `privacy.md` | stays in the project | The rule names paths of that project |
| project `.claude` | rule | `regulations.md` | stays in the project | The rule names paths of that project |
| project `.claude` | rule | `evals.md` | stays in the project | The rule names paths of that project |
| project `.claude` | skill | `build-step` | `house-rules` `build-step` |  |
| project `.claude` | skill | `verify` | `house-rules` `verify` |  |
| project `.claude` | skill | `dataset` | `eval-kit` `dataset` |  |
| project `.claude` | skill | `eval-run` | `eval-kit` `eval-run` |  |
| project `.claude` | skill | `compliance-review` | `reg-check` `compliance-review` |  |
| project `.claude` | skill | `port-step` | stays in the project | It ports code from one backup of earlier work |
| project `.claude` | skill | `export` | stays in the project | It zips one project for submission |
| project `.claude` | skill | `slice-plan` | `house-rules` `slice-plan` |  |
| project `.claude` | settings | `settings.json` | stays in the project | Permissions and hook wiring belong to the project |
| project `.claude` | make target | `setup` | this Makefile `setup` | Same use |
| project `.claude` | make target | `doctor` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `run` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `fmt` | this Makefile `fmt` | Same use |
| project `.claude` | make target | `lint` | this Makefile `lint` | Same use |
| project `.claude` | make target | `type` | this Makefile `type` | Same use |
| project `.claude` | make target | `test` | this Makefile `test` | Same use |
| project `.claude` | make target | `test-fast` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `test-model` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `test-claude` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `test-workflows` | this Makefile `test-workflows` | Same use |
| project `.claude` | make target | `lint-style` | this Makefile `lint-style` | Same use |
| project `.claude` | make target | `lint-code` | this Makefile `lint-code` | Same use |
| project `.claude` | make target | `lint-tests` | this Makefile `lint-tests` | Same use |
| project `.claude` | make target | `pii-scan` | this Makefile `pii-scan` | Same use |
| project `.claude` | make target | `secrets` | this Makefile `secrets` | Same use |
| project `.claude` | make target | `brief` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `docs` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `regcheck` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `eval` | this Makefile `eval` | Same use |
| project `.claude` | make target | `eval-compare` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `eval-benchmark` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `cost` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `label-check` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `profile-check` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `schema` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `ux-pack` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `eval-freeze` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `skills-lint` | this Makefile `skills-lint` | Same use |
| project `.claude` | make target | `eval-skills` | this Makefile `eval-plugin` | Same use |
| project `.claude` | make target | `worklog-*` | removed with the `work-log` plugin on 2026-12-13 | Git history keeps the code |
| project `.claude` | make target | `ai-inventory` | this Makefile `ai-inventory` | Tool in `reg-check` |
| project `.claude` | make target | `slice-check` | this Makefile `slice-check` | Tool in `house-rules` |
| project `.claude` | make target | `verify` | removed with the `work-log` plugin on 2026-12-13 | `make test-intent` reads the acceptance file |
| project `.claude` | make target | `approve` | removed with the `work-log` plugin on 2026-12-13 | Git history keeps the code |
| project `.claude` | make target | `evidence` | this Makefile `evidence` | Tool in `house-rules` |
| project `.claude` | make target | `mutate` | this Makefile `mutate` and `mutation` | `mutation APP=<app>` scores one app |
| project `.claude` | make target | `test-intent` | this Makefile `test-intent` | Tool in `house-rules` |
| project `.claude` | make target | `gates` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `time-mark` | stays in the project | It names apps, data or the clock of that project |
| project `.claude` | make target | `check` | this Makefile `check` | Same use |
| project `.claude` | make target | `export` | stays in the project | It names apps, data or the clock of that project |

## Adopt scoped context

A project turns on each part of the scoped context with a table in `devkit.toml`. Without the tables, the checks give the same result as before.

1. Add `[frontmatter]` with the `scopes` of the project. Add a block to each Markdown file with `python3 -m devkit_context stamp <path> --description "<one sentence>." --tags <kind>,<scope>`. `tags` lists the kinds and the tags in use.
2. Add `file_table = true` to `[structure]`, and a row for each code file to the file table of each folder `AGENTS.md`.
3. Add `[context]`, and a part "Context layers" with the rows L0 to L4 to the root `AGENTS.md`.
4. Run `python3 -m devkit_context check`. It exits 0 when each part is good.
5. For the team-build workflows, pass `contextRoot` with the folder of `house-rules` when the project has no `devkit_context` on its Python path.

## Run without install

Each plugin runs alone ([ADR 0004](adr/0004-each-plugin-runs-alone.md)). Run its code from the plugin folder with `PYTHONPATH=<plugin>/src python3 -m <module>`. The skills name this form. Use `uv sync` only to work on this repository. A project can copy the optional make targets from `docs/devkit.mk`.
