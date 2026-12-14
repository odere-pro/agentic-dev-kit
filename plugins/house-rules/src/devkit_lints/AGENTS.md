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
| `lint_structure.py`, `structure_shape.py` | Each feature folder has `AGENTS.md`, `TODO.md` and tests. Each `TODO.md` has an `AGENTS.md` next to it. Codes FS-01 to FS-07. Settings: `[structure]`. The front matter parser of `devkit_context` reads the block. With a `[frontmatter]` table, the first tag of `AGENTS.md` is `agents` and of `TODO.md` is `todo` |
| `lint_frontmatter.py` | FB-01 to FB-07: the front matter block of each Markdown file that is not exempt. `--base REF` adds FB-07, and a ref that does not resolve exits 2. Off until `[frontmatter]` exists. The block rules are in `devkit_context.block` |
| `lint_size.py` | SZ-01 module lines over `[lints] max_module_lines` (300), SZ-02 complexity over `[lints] max_complexity` (10), SZ-03 a module that does not parse. Complexity follows ruff `C901` |
| `lint_tests.py` | TL-01 no `sleep`, TL-02 no unseeded randomness, TL-03 no network, TL-04 each test asserts, TL-05 each test has `pytest.mark.req`. A line opts out with `# lint-tests: ok <reason>` |
| `lint_links.py` | D1 a relative link leads to a file, D2 each code fence closes, D3 a shell command names a real target, module or script, D4 an inline path exists. `[lints] link_checks` picks the checks |
| `lint_style.py` | ST-01 to ST-04 on Markdown prose. `[lints] ste_level` adds the `ste_check` findings ST-05 to ST-09. A file opts out with `<!-- lint-style: off <reason> -->` |
| `lint_imports.py`, `import_graph.py`, `python_only.py` | Hard rule 8: plugin code is Python with the standard library only. IM-01 an import that is not in the standard library or the same plugin. IM-02 hook code imports another plugin. IM-03 a network, unsafe or dynamic load. IM-04 a hook command that is not a `python3` script, or a bad timeout. IM-05 a module without a test. IM-06 a file that does not parse. IM-07 an import of an exempt module. IM-08 a shell script (`.sh`, `.bash`, `.zsh`, `.ps1`, `.bat`, `.cmd`) or a shebang that is not `python3`. IM-09 a shell call in code that is not a test: `os.system`, `os.popen`, `subprocess.getoutput`, `shell=True` or a first argument `bash`, `sh` or `zsh`. IM-10 an eval `scaffold.py` or other Python file outside `src` and `scripts` that imports a module that is not in the standard library or the same plugin. IM-11 a `Bash(...)` form in a `SKILL.md` or an agent file that does not start with `python3`, `PYTHONPATH=* python3`, `uv run python`, `make` or `git status`, `git diff`, `git log` or `git show`. Tests and fixture folders are exempt from IM-08 to IM-10. `[lints] imports_exempt`, `shell_exempt` and `bash_forms_exempt` list the known exceptions. The JavaScript files in `plugins/team-build/workflows/` are the script format of the Workflow tool and are not shell scripts |
| `lint_general.py` | No case-study words in `plugins/` and `docs/`. `out/` and `docs/delivery/` are skipped |
| `ste_check.py`, `ste_prose.py`, `ste_rules.py`, `ste_source.py`, `ste_python.py`, `ste_same.py`, `ste_commit.py`, `ste_import.py` | Simplified Technical English checks of Markdown, source comments and commit messages. `--same-code OLD NEW` exits 0 when two versions differ in comments only |
| `commit_lint.py` | The shape of commit messages: header, types, scope, subject words, line 2, trailers, PII and home paths, and the email of each commit in a range. Settings: `[commit]` |
| `skill_lint.py` | Skills, agents and eval cases are consistent. Each `make <target>` that a skill names exists |
| `skill_evals.py` | Each skill has at least one behaviour eval case: a case without the tag `trigger` that has a grader which loads the skill, and no `max: 0` on that grader. `[skills] trigger_only` in `devkit.toml` lists the skills that are exempt. `skill_lint` runs it |
| `eval_scaffolds.py` | No shell file in a plugin. The `context.scaffold_script` of each eval case is a `.py` file in the case folder, and its line 1 is the launcher line. The runner starts the script with `bash`. The launcher line then starts `python3 -I`. `skill_lint` runs it |
| `skill_layout.py` | Each skill folder has a `README.md` with 5 fixed headings, a `references` folder and an `examples` folder. The `Code` table of the README names files that exist, and it lists each module that a command in `SKILL.md` names. `skill_lint` runs it |
| `skill_forms.py` | A `SKILL.md` that names a `python -m devkit_*` or `uv run devkit-*` command of its own plugin also names the plugin form `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`, and its `allowed-tools` permits it. A command of another plugin needs the words "if the plugin `<name>` is installed". `skill_lint` runs it |
| `eval_graders.py` | GR-01 a `max: 0` grader names a tool that the case allows. GR-02 a case that says "Change no file" and allows Bash has a Bash grader with `max: 0` that catches each shell write and blocks no read. GR-03 each `tool_used` grader can fail. GR-04 a `pattern` or `input_match` has no inline flag such as `(?m)`: the grader engine is JavaScript, so a case uses the `flags` key. `SHELL_WRITE` is the one copy of the shell-write pattern |
| `eval_snapshot.py` | Runs one eval scaffold in an empty folder and records the files and the git state in `eval_scaffold_trees.json`. `test_eval_scaffold_runs.py` compares each scaffold with its record. `skill_new` adds the record of a new behaviour case |
| `skill_spec.py` | Reads and checks the TOML spec of one skill. A bad key exits 2 and names the key |
| `skill_render.py`, `eval_render.py`, `*.tmpl` | The text of each file of the skill standard from a spec: `SKILL.md`, `README.md`, the reference, the examples, the example test, the 3 eval cases and the `docs/devkit.mk` target. No disk writes |
| `skill_new.py` | `make skill-new SPEC=<file>`: writes each missing file of the standard, runs each example command for its real output, records the scaffold of a new behaviour case, then runs `skill_standard` and the STE check on the skill. It never changes a file that exists. `--dry-run` writes nothing |
| `skill_standard.py` | `make skill-standard`: one `OK` or `GAP` line for each skill. The `skill_lint` problems of the skill, S-01 a trigger case, S-02 a negative case, S-03 a test reads each example of a skill with code, S-04 the grader rules, S-05 the README links each reference and example. Not in `make check` yet |
| `manifest_sync.py` | `version` and `description` in `marketplace.json` equal those in each `plugin.json`. `skill_lint` runs it |
| `slice_check.py`, `changed_files.py` | One slice stays small and holds one requirement. Settings: `[slice]`. A `slice-override: <reason>` line in the plan file passes a large slice. `--budget` prints the settings and their source. `--plan <file>` checks a plan file |
| `slice_plan.py` | PL-01 to PL-10: the shape of a slice plan file. The first line, the numbering, the 5 fields in order, the line estimate against `lines`, and the IDs against `ids`. A `slice-override: slice <N> <reason>` line passes slice N |
| `verify.py` | Sorts the changed files into kinds, maps the kinds to the commands of `[verify]`, runs each command once and prints the report. `--list` runs nothing, `--all` runs the full gate. Exit 0, 1 or 2 |
| `red_green_report.py` | Prints the `RED` and `GREEN` lines of one requirement from the record of `red_green.py`. Exit 1 when a test has no red then green pair. Standard library only |
| `ste_suggest.py` | `ste_check --suggest <file>`: the profile from the path and the vocabularies from the repeated nouns, at most 3 |
| `ste_amend.py` | `ste_commit --amend-check`: HEAD is on no remote branch and nothing is staged. Prints `amend: ok` or the reasons |
| `evidence.py` | The evidence page of a slice: paths, counts, IDs and statuses, never source text. Settings: `[evidence]` |
| `red_green.py`, `red_green_record.py` | A pytest plugin that keeps the last two different results of each test. Load it with `pytest -p devkit_lints.red_green` |
| `intent.py`, `intent_render.py` | The test intent page of one app: for each Must, its criteria, tests, entry points and asserts |
| `mutation.py` | The mutation score gate of one app. Settings: `[mutation]`. Not in `make check` |
| `eval_copy.py`, `eval_table.py` | A plugin copy for `claude plugin eval` without its dependencies, and a Markdown table of an eval result. `eval_table <result> --record <file> [--date D]` appends one row for each result (date, model, cases, passed, pass rate, cost) and creates the file with a title, an intro and the header when it is missing. A case counts as passed when each run of it passed |
| `shared_copies.py` | SC-01 to SC-04: each copy of `devkit_config` and `devkit_privacy` equals the source in `pii-guard`, and each plugin that imports one holds a copy. `make lint-shared` runs it |
| `settings.py` | Typed reads of `devkit.toml` tables. A wrong type names its key and exits 2. `frontmatter_table` checks `[frontmatter]`: a tag in lower-case kebab case, `kinds` not empty and with `record` |
| `structure_tables.py`, `structure_imports.py` | The feature folder checks of `lint_structure`. FS-08 a code file without a row in the file table of the folder `AGENTS.md`, or a row without a file. FS-09 a feature folder without a row in the feature map of its root, or a row without a folder. FS-10 an import of a feature that the map row does not name. FS-11 a cycle in the feature map. FS-12 an import of a submodule of a different feature. FS-13 a file in a `tests` folder that is not a test file. FS-14 a banned path, or a folder outside its `only_at` path. `feature_map` gives the parsed map. The imports are read with `ast`, and the code does not run. An import by a text value (`importlib.import_module`, `__import__`) is not seen. A file that does not parse gets FS-10. Settings: the `[structure]` keys of `settings.FEATURE_DEFAULTS`. Each check is off by default. FS-13 needs `tests_named = true` and `tests = "folder"` |

- **Run:** `uv run pytest plugins/house-rules`: runs the tests of this folder.
- **Tests:** `test_*.py` next to the modules. `conftest.py` holds a small marketplace and a skill spec for the skill tests. Each test has a requirement id. `test_devkit_mk.py` checks that `docs/devkit.mk` holds each `make` target that a skill names. `test_skill_plugin_forms.py` runs each plugin-form module with `--help` from a copy of its plugin. `test_eval_scaffold_runs.py` runs each eval scaffold with `bash` in an empty folder and a minimal environment. It compares the files and the git state with `eval_scaffold_trees.json`. A copied fixture file counts as `fixture`. Another file counts as its hash.
