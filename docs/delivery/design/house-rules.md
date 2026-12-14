---
description: "Design card: house-rules gets the ste skill, a style checker, two general skills and two agents."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: house-rules

Bottom line: house-rules gets the `ste` skill, a checker for 6 STE finding types, two generic skills and two agents. Stream folder: `plugins/house-rules`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| HR-01 | `ste_import SRC DEST` strips one wrapper of 1 or 2 backticks and its pad space from each line. It drops the blank separator lines and puts one blank line around headings, fences, tables and lists |
| HR-02 | `ste_import --check DIR` exits 1 when a wrapped line remains, else 0 |
| HR-03 | `skills/ste/references/` holds `rules.md` (from `STE-SD.md`) and 8 files `vocabulary-<n>-<slug>.md`. Each file starts with `<!-- lint-style: off imported standard with counter-examples -->` |
| HR-04 | `ste_check FILE --profile P [--vocab 1,8] [--glossary G]` prints `file:line: rule type detail` for each finding. Exit 1 on a finding, 2 on a bad argument |
| HR-05 | `--vocab` takes 1 to 3 numbers. 4 numbers or an unknown profile gives exit 2 |
| HR-06 | `ste_check` reads prose only. It skips front matter, code blocks, inline code and tables |
| HR-07 | `[lints] ste_level`: 0 (default) runs ST-01 to ST-04. 1 adds modal, contraction, Latin and abbreviation findings. 2 adds the "Do not use" words of `[lints] ste_vocab` |
| HR-08 | Skill `ste`: modes Write, Rewrite, Audit and Fix; targets for docs, comments and commits; the commit rule; 14 profiles equal to `PROFILES`; at most 3 vocabularies; checker step with at most 3 passes; "Checker not run" when the module is missing; a report |
| HR-09 | Skill `build-step`: find the requirement ID in the spec, write a failing test with `@pytest.mark.req("<ID>")`, make the smallest change, then run `verify`. It never edits a test to pass |
| HR-10 | Skill `verify`: map changed files to checks, print each command and its tail, use one report shape. It never says "passed" without a run |
| HR-11 | Agent `reviewer` is read-only and returns one JSON verdict of 30 lines or less. Agent `tester` writes tests only, each with a requirement ID, and shows red first |
| HR-12 | Each new skill and agent has an eval case. No case-study word in the plugin |
| HR-13 | `ste_check` reads the comments and docstrings of source files. It skips code lines, tool directives, licence lines and doctests. A TODO or FIXME without an owner or ticket gives a `todo-owner` finding |
| HR-14 | `ste_check --commit-msg PATH\|-` and `make ste-commits RANGE=A..B` check commit messages. The subject kinds are subject-length, subject-mood, subject-full-stop and body-separator. Each finding prints the short SHA and the line |
| HR-15 | `ste_check` routes each input by type: `.md` to the Markdown rules, source suffixes to `ste_source`, commit messages to `ste_commit`. `--format json` prints a list of findings with `path`, `line`, `rule`, `kind` and `detail`. Exit 1 on a finding, 2 on a bad argument |
| HR-16 | `eval_copy SRC DEST` copies a plugin and removes `dependencies` from the manifest of the copy. The source does not change. `make eval-plugin` evaluates the copy, because the eval sandbox drops a plugin with a dependency |

## The 6 finding types of `ste_check`

| Type | Rule | Detection |
|---|---|---|
| sentence length | SD-4.1 | Word count over the profile limit; 20 in numbered steps |
| do not use | SD-1.6 | A word from the "Do not use" column of a selected vocabulary |
| modal verb | SD-3.7 | should, may, might, could, would, shall, need to |
| contraction | SD-4.3 | A word with an apostrophe contraction, for example "don't" |
| Latin abbreviation | SD-1.11 | e.g., i.e., etc., vs., cf., viz., et al. |
| undefined abbreviation | SD-1.9 | A capital token of 2 to 6 letters with no "(...)" at first use and not in the glossary |

Modules: `ste_import.py`, `ste_rules.py` (profiles, patterns, vocabulary parser), `ste_check.py` (scan and CLI). The vocabulary folder is `Path(__file__).parents[2] / "skills/ste/references"`. Fixtures go to `tests/fixtures/ste/`: `faults.md` (one finding of each type), `clean.md`, `wrapped.md`. `faults.md` starts with the lint-style off line.

Ideas for `build-step`, `verify`, `reviewer` and `tester` come from the case-study versions. Write them new and general: no app names, no requirement prefixes of one project.

## Tasks

| Task | Files | Acceptance |
|---|---|---|
| HR-T1 import | `ste_import.py`, `test_ste_import.py`, `tests/fixtures/ste/wrapped.md`, `skills/ste/references/*.md` (9 files); fix ST-01 in `evals/code-over-model/graders/verdict.md` | `uv run pytest plugins/house-rules -q -k ste_import`; `uv run python -m devkit_lints.ste_import --check plugins/house-rules/skills/ste/references`; `test $(ls plugins/house-rules/skills/ste/references/vocabulary-*.md \| wc -l) -eq 8` |
| HR-T2 checker | `ste_rules.py`, `ste_check.py`, `lint_style.py` (`ste_level`), `test_ste_check.py`, `test_ste_level.py`, `tests/fixtures/ste/faults.md`, `clean.md` | `uv run pytest plugins/house-rules -q -k "ste_check or ste_level"`; `uv run python -m devkit_lints.ste_check plugins/house-rules/tests/fixtures/ste/clean.md --profile design-proposal` |
| HR-T3 ste skill | `skills/ste/SKILL.md`, `test_ste_skill.py`, `evals/ste-trigger/`, `evals/ste-audit/` | `uv run pytest plugins/house-rules -q -k ste_skill`; `uv run python -m devkit_lints.skill_lint --root plugins/house-rules` |
| HR-T4 skills and agents | `skills/build-step/`, `skills/verify/`, `agents/reviewer.md`, `agents/tester.md`, `plugin.json` (agents, 0.3.0), `README.md`, 4 evals | `uv run python -m devkit_lints.skill_lint --root plugins/house-rules`; `claude plugin validate plugins/house-rules` |

## Gate

`uv run pytest plugins/house-rules -q`; `uv run ruff check plugins/house-rules`; `uv run mypy plugins/house-rules/src`; `uv run python -m devkit_lints.skill_lint --root plugins/house-rules`; `uv run python -m devkit_lints.lint_style --root plugins/house-rules`; `uv run python -m devkit_lints.lint_code --root plugins/house-rules`; `uv run python -m devkit_lints.lint_tests --root plugins/house-rules`; `claude plugin validate plugins/house-rules`; `! grep -rnIiwE 'referral-check|ticket-radar|refcheck|caseshared|cgm|acme|rehearsal|[RT]-M[0-9]+' plugins/house-rules`.

## Integrate step adds

- `pyproject.toml`: `[project.scripts] devkit-ste-check = "devkit_lints.ste_check:main"`.
- `devkit.toml`: `[lints] ste_level = 1`. Then fix each finding in the repo docs.
- `Makefile`: `ste-check` target (`$(UV) python -m devkit_lints.ste_check $(FILE) --profile $(PROFILE)`).
- `marketplace.json`: the house-rules description names `ste`, `build-step` and `verify`.

Out of this card: `slice-plan`, `req-trace`, hooks, `approval_guard.py` and the harness lints wait for the harness build.
