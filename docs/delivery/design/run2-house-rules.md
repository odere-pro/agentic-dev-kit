---
description: "Design card: house-rules gets the 6 harness tools, the `slice-plan` skill and the general subtly-wrong rule."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: run 2, house-rules

Bottom line: house-rules gets the 6 harness tools, the `slice-plan` skill and the general subtly-wrong rule. Stream folder: `plugins/house-rules`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| HR-13 | `changed_files.py` and `slice_check.py` come from the case-study `scripts/` at `d916220`, with their tests. They import only `devkit_lints` and `devkit_config` |
| HR-14 | `[slice] lines = 300`, `ids = 1`, `ref_pattern = "[A-Z]+-[MS]\d+"`, `plan = "out/slice-plan.md"` are defaults. A missing table uses them. A value of the wrong type gives exit 2 with the key name |
| HR-15 | `slice_check --base REF`: over the budget and no `slice-override:` line gives exit 1. `--report` prints the counts and exits 0. A bad base gives exit 2 |
| HR-16 | `evidence --base REF --app A` writes `[evidence] page` (default `out/evidence.md`). It reads `[evidence] verdict` and `red_green`, and `[worklog] log`. Exit 1 when a code file has no test |
| HR-17 | `evidence` gets the acceptance rows from a child `python -m devkit_worklog.acceptance --app A`. When `importlib.util.find_spec` finds no `devkit_worklog`, the page says "verify is not available" |
| HR-18 | `red_green.py` is a pytest plugin (`-p devkit_lints.red_green`). It writes `[evidence] red_green` (default `out/red-green.jsonl`), one record per marked test, with UTC stamps |
| HR-19 | `intent.py` (source `test_intent.py`, renamed so pytest does not collect it) reads `[worklog] acceptance` (default `{app}/spec/acceptance.yaml`). It writes `[evidence] intent` (default `{app}/docs/test-intent.md`) |
| HR-20 | `mutation.py` reads `[mutation] threshold = 80`, `target = 90`, `report = "{app}/docs/mutation.md"`, `stage = "out/mutate"`. Below the threshold: exit 1. Below the target: a warning, exit 0. A value outside 0 to 100: exit 2 |
| HR-21 | Each tool runs as `python -m devkit_lints.<tool>`: `slice_check`, `changed_files`, `evidence`, `red_green` (help only), `intent`, `mutation`. Exit 0 pass, 1 finding, 2 bad input |
| HR-22 | Skill `slice-plan` from the case-study `.claude/skills/slice-plan/SKILL.md`. It reads `devkit.toml [slice]` and writes the `plan` path only. Example IDs use `AB-M3` |
| HR-23 | Evals `evals/slice-plan-large-feature` and `evals/slice-plan-small-fix` from the case-study `claude-evals/`. Fixtures use `app/src/app/` and a `devkit.toml`. No case-study word |
| HR-24 | `rules/subtly-wrong.md` holds 4 items: dates and time zones, empty lists, label drift (prompt and model labels), key fallback. No project file or function name |
| HR-25 | `session_rules.py` prints `subtly-wrong.md` with the other rules. A test checks the 4 item names in its output |
| HR-26 | `rules/working.md` section 5, `build-step` and `tester` forbid comments and docstrings in code. Each names 3 ways out for an old comment: do the work, move the text to the folder `AGENTS.md` or an ADR, add a `TODO.md` item. Runtime text goes in an explicit `description=` argument. `reviewer` flags a new comment or docstring. `lint_code` counts each docstring and each docstring line. It allows licence and encoding lines, as `ste_source` does |
| HR-27 | `lint_structure` reads `[structure] roots`, `fixed` and `tests`. Each feature folder has `AGENTS.md` (front matter, `# <folder>`, Bottom line, Why, How), `TODO.md` (front matter, `# TODO: <folder>`, a bottom line count equal to the table rows) and tests. Each `TODO.md` has an `AGENTS.md` next to it. Codes FS-01 to FS-07. A bad setting exits 2 |
| HR-29 | Golden sets `golden_lint_code.yaml` and `golden_lint_structure.yaml` give the exact output of `lint_code` and `lint_structure` for each labelled sample. The eval cases `build-step-feature-folder`, `build-step-runtime-description` and `reviewer-docstring-and-folder` and the team-build case `developer-feature-folder` cover the new rules. A test checks the start state of each fixture |
| HR-28 | `rules/working.md` section 6, `build-step` and `tester` say: a new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change, and a fact or an open item goes there, not into code. Section 6 shows both shapes |

## Interfaces

- Paths come from `devkit_config.table(root, "<table>", DEFAULTS)`. No module holds a project path outside its `DEFAULTS`.
- `mutation` runs `mutmut` through an injected runner. Tests pass a fake runner and a fake date. No test starts `mutmut`.
- `changed_files` runs `git` in a `tmp_path` repo that the test makes. No network.
- Tests carry `@pytest.mark.req("HR-nn")`. Fixture IDs use `AB-M1` and `AB-S1`.
- Each module stays at 300 lines or less. Split `evidence.py` (210 lines) into `evidence.py` and `evidence_rows.py` when the port grows it.

## Acceptance

- `uv run pytest plugins/house-rules -q -k "slice or changed or evidence or red_green or intent or mutation"`
- `uv run pytest plugins/house-rules -q -k "subtly or session"`
- `uv run python -m devkit_lints.slice_check --base HEAD --report`
- `uv run python -m devkit_lints.skill_lint --root plugins/house-rules`

## Integrate step adds

- `pyproject.toml`: scripts `devkit-slice-check`, `devkit-evidence`, `devkit-intent`, `devkit-mutation` (each `devkit_lints.<tool>:main`).
- `Makefile`: `slice-check` (`BASE`, `REPORT`), `evidence` (`BASE`, `APP`), `test-intent` (`APP`), `mutation` (`APP`); `check` runs `slice-check REPORT=1 BASE=HEAD`.
- `devkit.toml`: `[slice] lines = 300`, `ids = 1`; `[mutation] threshold = 80`, `target = 90`.
- `marketplace.json`: house-rules version 0.4.0; description names `slice-plan`.
- `docs/migration.md`: the phase H rows `slice-plan`, `slice-check`, `evidence` and `test-intent` move to house-rules.
