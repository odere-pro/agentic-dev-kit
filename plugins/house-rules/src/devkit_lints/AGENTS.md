---
description: "House lints: comments, size, tests, links, style, structure, commits, slices, evidence, intent and mutation."
tags: [agents, devkit_lints]
timestamp: 2026-12-12T12:00:00Z
---

# devkit_lints

**Bottom line:** Each module is one lint or one gate. Each runs as `python -m devkit_lints.<module>` and exits 0 on pass, 1 on a finding and 2 on bad input.

## Why

A rule that code checks does not drift. A prompt can only ask. The STE modules use the standard library only, so they run from the plugin folder with `PYTHONPATH=<plugin>/src`. The package imports `devkit_config` only when a lint needs the project settings.

## How

| File | What it holds |
|---|---|
| `lint_code.py` | No comments and no docstrings in Python. Tool directives, a shebang, encoding lines and licence lines stay. The summary counts comments, docstrings and docstring lines. `[lints] code_comments = "allow"` turns it off |
| `lint_structure.py`, `structure_shape.py` | Each feature folder has `AGENTS.md`, `TODO.md` and tests. Each `TODO.md` has an `AGENTS.md` next to it. Codes FS-01 to FS-07. Settings: `[structure]` |
| `lint_size.py` | SZ-01 module lines over `[lints] max_module_lines` (300), SZ-02 complexity over `[lints] max_complexity` (10), SZ-03 a module that does not parse. Complexity follows ruff `C901` |
| `lint_tests.py` | TL-01 no `sleep`, TL-02 no unseeded randomness, TL-03 no network, TL-04 each test asserts, TL-05 each test has `pytest.mark.req`. A line opts out with `# lint-tests: ok <reason>` |
| `lint_links.py` | D1 a relative link leads to a file, D2 each code fence closes, D3 a shell command names a real target, module or script, D4 an inline path exists. `[lints] link_checks` picks the checks |
| `lint_style.py` | ST-01 to ST-04 on Markdown prose. `[lints] ste_level` adds the `ste_check` findings ST-05 to ST-09. A file opts out with `<!-- lint-style: off <reason> -->` |
| `lint_general.py` | No case-study words in `plugins/` and `docs/`. `out/` and `docs/delivery/` are skipped |
| `ste_check.py`, `ste_prose.py`, `ste_rules.py`, `ste_source.py`, `ste_python.py`, `ste_same.py`, `ste_commit.py`, `ste_import.py` | Simplified Technical English checks of Markdown, source comments and commit messages. `--same-code OLD NEW` exits 0 when two versions differ in comments only |
| `commit_lint.py` | The shape of commit messages: header, types, scope, subject words, line 2, trailers, PII and home paths, and the email of each commit in a range. Settings: `[commit]` |
| `skill_lint.py` | Skills, agents and eval cases are consistent. Each `make <target>` that a skill names exists |
| `skill_layout.py` | Each skill folder has a `README.md` with 5 fixed headings, a `references` folder and an `examples` folder. The `Code` table of the README names files that exist, and it lists each module that a command in `SKILL.md` names. `skill_lint` runs it |
| `slice_check.py`, `changed_files.py` | One slice stays small and holds one requirement. Settings: `[slice]`. A `slice-override: <reason>` line in the plan file passes a large slice |
| `evidence.py` | The evidence page of a slice: paths, counts, IDs and statuses, never source text. Settings: `[evidence]` |
| `red_green.py` | A pytest plugin that keeps the last two different results of each test. Load it with `pytest -p devkit_lints.red_green` |
| `intent.py`, `intent_render.py` | The test intent page of one app: for each Must, its criteria, tests, entry points and asserts |
| `mutation.py` | The mutation score gate of one app. Settings: `[mutation]`. Not in `make check` |
| `eval_copy.py`, `eval_table.py` | A plugin copy for `claude plugin eval` without its dependencies, and a Markdown table of an eval result |
| `settings.py` | Typed reads of `devkit.toml` tables. A wrong type names its key and exits 2 |

- **Run:** `uv run pytest plugins/house-rules`: runs the tests of this folder.
- **Tests:** `test_*.py` next to the modules. Each test has a requirement id.
