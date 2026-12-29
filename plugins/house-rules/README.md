---
description: "The guide to the plugin house-rules: standing rules, lints and checks for work with AI."
tags: [readme, house-rules]
timestamp: 2026-12-08T00:26:40Z
---

# house-rules

Standing rules for work with AI: code before model, outcome tests, determinism, Simplified Technical English. Skills ste, build-step, slice-plan and verify. Lints, a slice check, an evidence page, test intent and mutation enforce the mechanical part.

## Use it

1. Start a new session. A hook gives Claude the working rules and the writing rules. You start nothing.
2. Build one requirement of your spec, test first. Write this in Claude Code, with the ID of the requirement:

   ```text
   /house-rules:build-step REQ-10
   ```

3. Before you call the work done, run the checks for the changed files:

   ```text
   /house-rules:verify
   ```

4. Read the report. It gives `PASS` or `FAIL` for each command. The `Left:` line names the work that is not done.
5. Add your own test command. Set `python` and `full` in the `[verify]` table of `devkit.toml`.

## What it does

A SessionStart hook adds two rule files to the context. One says how to work: code before model, outcome tests, determinism. One says how to write: Simplified Technical English. Four lints check the mechanical part.

## Skills and agents

| Name | Kind | Use |
|---|---|---|
| `ste` | skill | Write, rewrite, audit or fix text in Simplified Technical English. Fix mode edits docs, source comments or commit messages |
| `build-step` | skill | Build one requirement: failing test first, smallest change, then `verify`. `make red-green REQ=<ID>` prints the red and green lines from the test record |
| `verify` | skill | Run the checks for the changed files and report each command with its tail. `make verify-changed` picks and runs them |
| `reviewer` | agent | Read a diff and return one JSON verdict. It never edits a file |
| `tester` | agent | Write tests only, each with a requirement ID, red first |

## The ste skill

The `ste` skill has four modes. Write makes new text. Rewrite converts text that you paste in the chat. Audit lists findings and changes nothing. Fix edits files in place.

Fix mode has three targets:

| Target | Input | Checked by |
|---|---|---|
| Docs | Markdown files, or a glob of them | Prose rules of Markdown |
| Comments | Source files with comments or docstrings | Comment and docstring rules. Code lines are skipped |
| Commits | `HEAD`, a message file or a git range | Subject and body rules of commit messages |

For commits, Fix mode proposes each new message in a file. It amends `HEAD` only when you ask for it and the commit is not pushed. Fix mode never rewrites an older commit.

The checker picks its rules from the input. A `.md` file uses the Markdown rules. A source file uses the source rules. A commit message uses the commit rules.

The eval record of the skill is in [docs/ste-evals.md](docs/ste-evals.md). It gives the cases, the model, the results and the cost.

## The checker

`ste_check` routes each input to its rule set. It prints one line for each finding, as `file:line: rule type detail`. Use `--format json` to get a list of findings for a script or a tool. Each item has `path`, `line`, `rule`, `kind` and `detail`.

| Input | Command |
|---|---|
| Markdown file | `make ste-check FILE=docs/guide.md` |
| Source file | `make ste-check FILE=src/app.py` |
| Commit message from stdin | `ste_check --commit-msg -` |
| Commits in a range | `make ste-commits RANGE=main..HEAD` |
| Profile and vocabularies of a file | `make ste-suggest FILE=docs/guide.md` |
| Can HEAD be amended | `make ste-amend-check` |

`make ste-commits` checks every commit in the range. Each finding line starts with the first seven characters of the commit ID.

## Size lint

`lint_size` keeps code small. Run `make lint-size`.

| Code | Finding |
|---|---|
| `SZ-01` | A module has more lines than `[lints] max_module_lines` |
| `SZ-02` | A function has more complexity than `[lints] max_complexity`. The count follows ruff `C901` |
| `SZ-03` | A module does not parse |

Test modules count only when `[lints] size_tests = true`. `lint_code` bans comments and docstrings in Python code. A docstring is a comment: module, class, function and attribute docstrings are findings. Tool directives, a shebang, encoding lines and licence lines stay. The last line gives the count of comments, of docstrings and of docstring lines. `[lints] code_comments = "allow"` turns it off.

## Structure lint

`lint_structure` checks the feature folders. Run `make lint-structure`.

| Code | Finding |
|---|---|
| `FS-01` | A feature folder, a feature root or a fixed folder has no `AGENTS.md` |
| `FS-02` | An `AGENTS.md` has no front matter with `description`, `tags` and `timestamp`, no `# <folder>` heading, no `**Bottom line:**` line, or no `## Why` or `## How` heading |
| `FS-03` | A feature folder has no `TODO.md` |
| `FS-04` | A `TODO.md` has no front matter, no `# TODO: <folder>` heading (at the repo root, any `# TODO: <name>`), no bottom line or no table, or a row has no value under Who decides |
| `FS-05` | The count in the bottom line of a `TODO.md` is not the count of table rows |
| `FS-06` | A `TODO.md` outside a feature folder has no `AGENTS.md` in the same folder. In a feature folder, FS-01 gives this finding |
| `FS-07` | A feature folder has no `test_*.py` file |

A feature folder is a folder directly under a feature root. Hidden folders, `__pycache__` and `*.egg-info` are not features. `[structure]` in `devkit.toml` sets the roots, the fixed folders and where tests sit.

### Golden sets and eval cases

- `tests/fixtures/lints/golden_lint_code.yaml` holds labelled Python samples. Each sample gives the exact count of comments, docstrings and docstring lines. The set covers each docstring kind and holds hard negatives, such as tool directives and assigned strings.
- `tests/fixtures/lints/golden_lint_structure.yaml` holds labelled folder trees. Each tree gives the exact problem list. The set covers FS-01 to FS-07 and holds clean trees.
- `test_lint_golden.py` runs both sets in `make test`.
- The eval cases `build-step-feature-folder`, `build-step-runtime-description`, `build-step-comments` and `reviewer-docstring-and-folder` check the agent side. `test_eval_fixtures.py` checks that their fixtures start in the stated state.

## Import lint

`lint_imports` keeps plugin code small and safe. Run `make lint-imports`. It reads each module under `plugins/*/src` and `plugins/*/scripts`. It skips test files and the folders `tests`, `fixtures` and `evals`, unless hook code imports them.

| Code | Finding |
|---|---|
| `IM-01` | A module imports a module that is not in the standard library and not in the kit |
| `IM-02` | Hook code imports from another plugin. Hook code is each script in `hooks/hooks.json` and the modules that it imports |
| `IM-03` | A module imports a network or unsafe module, or calls `eval`, `exec`, `compile` or `__import__`. In hook code, a call to `import_module` is also a finding |
| `IM-04` | A hook command is not `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`, the script is missing, or the timeout is not 1 to 10 seconds |
| `IM-05` | A module has no test. A test counts when its file name or one of its imports names the module |
| `IM-06` | A module does not parse |
| `IM-07` | A module imports a module of `imports_exempt`. Only test code can use an exempt module |

`[lints] imports_exempt` lists modules that `IM-01` skips. This repo lists the two pytest plugins `red_green.py` and `hook_testkit.py`, because a pytest plugin imports `pytest`.

`coverage_files` reads the coverage data of the last `make test`. Run `make coverage-files`. It fails when a plugin module has less coverage than `COV_FILE_MIN`, 80% by default.

## Link lint

`lint_links` checks that each Markdown file points at real things. Run `make lint-links`.

| Code | Finding |
|---|---|
| `D1` | A relative link leads to no file |
| `D2` | A code fence never closes |
| `D3` | A command in a shell block names a make target, a Python module, a script or a `uv sync --extra` that does not exist |
| `D4` | A path in inline code starts at a folder of the repo, but the path does not exist |

`D3` skips a name with a placeholder in angle brackets, such as `scripts/<script>.py` or `make <target>`. It checks the other names of the command.

`D4` skips a path that starts with `/`, such as an API route or a path in a container. It reads a path that starts with `../` from the folder of the document. It skips such a path when the path leaves the repo.

`[lints] link_checks` picks the checks. A repo whose docs name paths of another project can turn `paths` off.

## Commit lint

`commit_lint` checks the shape of a commit message. `ste_commit` checks its words.

| Code | Finding |
|---|---|
| `bad-header` | The header is not `type(scope): subject` or a `Revert "..."` line from git |
| `bad-type`, `no-scope`, `subject-words` | The type, the scope or the subject word count breaks `[commit]` |
| `no-blank-line` | Line 2 is not blank |
| `trailer` | The message has a trailer that `[commit] forbid_trailers` names |
| `pii` | The message has a PII kind from the pii-guard policy, or a home path. The line names the kind, never the value |
| `identity` | In a range, the author or committer email is not `[commit] identity_email` |

Run `make commit-lint RANGE=main..HEAD` for a range or `make commit-lint FILE=<file>` for one message. The lint skips merge commits.

## Hooks

| Hook | Event | Setting | What it does |
|---|---|---|---|
| `session_rules.py` | `SessionStart` | always on | Adds the rule files to the context |
| `post_edit_fix.py` | `PostToolUse` on `Write`, `Edit`, `MultiEdit` | `[hooks] python_fix = true` | Runs `ruff check --fix` and `ruff format` on the one `.py` file that Claude wrote |
| `stop_check.py` | `Stop` | `[hooks] stop_check = true` | Runs `ruff check` on the `.py` files that git lists as changed. It blocks one time with the ruff lines |

- **Off by default.** A project turns each hook on in `devkit.toml`. `[hooks] fix_exclude` lists `fnmatch` patterns of paths that both hooks skip.
- **Fail open.** A hook that cannot run writes one line with a stable code, such as `tool-timeout`, and exits 1. Claude goes on.
- **Project tools only.** Ruff comes from the project `.venv/bin/`. Git comes from `PATH` and runs no program from the repo settings.
- **Project only.** The root is `CLAUDE_PROJECT_DIR`. If it is not set, or the session is outside it, the hooks do nothing.
- **Shared edge.** `scripts/hook_io.py` is the source copy of the hook edge. `scripts/hook_cases.py` runs a hook as its own process for a test. [Decision record 0002](../../docs/adr/0002-one-hook-edge-copied-per-plugin.md) gives the reason.

## Needs

None for the hooks. The fix and Stop hooks need ruff in the project `.venv`. The lints run with `python3` 3.11 or later and the standard library only. They need no package install.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install house-rules@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
