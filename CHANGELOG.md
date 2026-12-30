---
description: "The changes of each plugin, for each version."
tags: [changelog, root]
timestamp: 2026-12-12T02:25:05Z
---

# Changelog

This file lists the changes of each plugin release. The owner sets the tags.

## Not released

### eval-kit 0.5.0: a new version for the changes since 0.4.0

- The code of eval-kit changed after the tag of 0.4.0, but the version did not. `claude plugin update` compares versions, so an installed copy did not get the changes. The new version sends them.
- A threshold that fails on one split now fails the run with exit code 1. An app that passed with 0.4.0 can fail now.
- The commands run from the plugin folder with `python3`, without `uv` and without a second plugin. The skills `dataset` and `eval-run` give both forms.
- Each skill has a README, references and an example.

### house-rules 0.9.6: `lint_links` skips an absolute path and a placeholder

- D4 now skips each path in inline code that starts with `/`, such as the API route `/v1/runs`. Before, the lint looked for it on the disk of the computer, so the result was different on each computer.
- D4 now reads a path that starts with `../` from the folder of the document. Before, it read the path from the root of the repo. D4 skips such a path when it leaves the repo.
- D3 now skips a name with a placeholder in angle brackets, such as `scripts/<script>.py`, `make <target>` or `make <lint|test>`. It still checks the other names of the command.

### pii-guard 0.5.5, reg-check 0.5.7, house-rules 0.9.5: a row of short numbers is not a card

- A row of numbers with 1, 2, 3 or 5 digits each, such as rates in a log, does not count as a card now. Before, about 8% to 10% of such rows passed the Luhn check. A card now needs the groups of a card and one kind of separator.
- A card next to a different number in the same row now counts. Before, a year or a row number before the card hid it.
- The search now tries each group in a row, so more rows of 4-digit numbers count as a card. The README of pii-guard gives the measured limits.
- reg-check and house-rules hold the same copy of `devkit_privacy`.

### This repo: a site on GitHub Pages

- The folder `site/` holds an Astro app. It is one page: a guide with an overview, the first install, a part for each plugin, the settings and the fixes. It reads the plugin files at build time.
- The sidebar shows the parts with their reading time, the part of the page read and a search. The search goes to the row of a plugin, a skill or an agent.
- A button hides each sidebar, and its edge changes its width with a drag, a click or the arrow keys. The browser keeps both. The content uses all of the free width.
- The addresses of the first version, such as `/plugins/reg-check/`, do not exist now. The page for a wrong address links to each part of the guide.
- The workflow `.github/workflows/pages.yml` checks the site on each pull request and publishes it from `main`.
- `.claude/settings.json` enables `astro-kit` from the marketplace `ui-components-marketplace`. The install also enables `design-principles` and `storybook-kit`, because `astro-kit` needs them.

### This repo: the site uses version 1.0.0 of its components

- The 4 `@odere-pro` packages of `site/` change from 0.5.0 to 1.0.0. The plugin `astro-kit` 1.0.4 and the installed components now agree.
- The mode button has one label, "Dark mode". It is pressed in the dark mode. Before, its label changed with the mode.
- The copy button is inside the code block. Code in a sentence is italic and has a colour.
- A long label in the outline has one line and ends with "…". The pointer shows the full text.
- On a small screen, the search button does not cover the name of the site. It shows no keys in a window of less than 480 px.
- `site/pnpm-workspace.yaml` lets pnpm install these exact versions before they reach the minimum release age.

### All plugins: "Use it" in each README

- Each plugin README now has the section "Use it": the first steps after the install, with the commands to write. The site shows these steps.
- The plugin code and the plugin versions do not change.

### gateway-guard 0.3.3: the guard knows `httpx2`

- The defaults of `http_client_pattern` and `http_call_pattern` now include `httpx2`. Before, an import of `httpx2` or a call such as `httpx2.AsyncClient(` outside the gateway folder passed. The gateway folder and the exempt paths work as before.
- A project that sets these keys in `devkit.toml` keeps its own patterns.

### house-rules 0.9.4: `lint_links` does not stop on a path with a `*`, and `lint_tests` knows `httpx2`

- D4 now skips an absolute path with a `*` in inline code, such as `/tmp/shots/*.png`. Before, the lint stopped with a `NotImplementedError` and checked no more files. An absolute path without a `*` works as before.
- D4 reads a `**` inside a name, such as `docs/**.md`, as one `*` on each Python version. Before, the lint stopped with a `ValueError` on Python 3.12 and older.
- TL-03 of `lint_tests` now flags a network call of `httpx2` in a default test. A project with such a test gets a new finding.

### reg-check 0.5.6: one start of the models loader for each check run

- A check run of one app now starts the models loader of the project one time. Before, GDPR-06, AIA-05 and NIS2-03 each started it with the same input. Each rule still gives its own finding, and the statuses do not change.
- The next check run starts the loader again, so it sees a change of the models file.

### pii-guard 0.5.4, reg-check 0.5.5, house-rules 0.9.3: the output hook reads each line as a line

- The output hook now alerts on an email or a phone number at the start of a line of tool output. Before, it searched JSON text, where a line break is a backslash and the letter `n`. The email and phone checks do not accept a letter before the value, so they missed it.
- The hook now searches the strings, the keys and the numbers of the output, with a line break between them. A tab stays a tab, so the special case for a tab is not there now.
- The marker `pii-scan: synthetic` works as before: in any place of the output fields it stops the alert for the full output.
- The email check does not accept `pytest.mark` or `pytest.fixture` as a domain. With real line breaks, a decorator on a context line of `grep` counted as an email. Such a line has a line number and a hyphen before `@pytest.mark`. An email after a line number still counts. reg-check and house-rules hold the same copy of `devkit_privacy`.
- The README of pii-guard lists what the output hook does not find.

### This repo: less CPU time in `make test`

- `make test` unsets `PYTHONDONTWRITEBYTECODE`. The Claude desktop app sets this variable in its sessions, so a new worktree never got a bytecode cache. Each child process of a test then compiled `coverage` again, and a run was at the edge of `TEST_CPU_BUDGET`.
- Two tests of `reg-router` no longer render the documents of the other skills.

### storybook-kit: the plugin has a new home

- The plugin is now in the marketplace `ui-components-marketplace`, in the repo `odere-pro/ui-components-marketplace`. The skills and the commands keep their names.
- If a project enables `storybook-kit@agentic-dev-kit`, add the new marketplace and enable `storybook-kit@ui-components-marketplace`.
- `make lint-sources` moved with it.

### team-build 0.8.0: the worker can load a skill

- The `worker` agent has the `Skill` tool. `worker` and `developer` look for a skill that fits before they write, and run its commands through `devkit_tasks run`. The other agents do not change.

### pii-guard 0.5.3, reg-check 0.5.4, house-rules 0.9.2: a personnummer in each common pasted form

- `mask` and `find_pii` now find a personnummer with spaces, tabs or a dash variant between the two parts. Examples are a no-break space, an en dash and a minus sign. They also find a number with invisible characters in it, such as a soft hyphen or a zero-width space. Before, they missed 13 of 18 tested forms, so the hooks and the scan also missed them.
- If a space or a tab separates the two parts, only a number with a valid date and a valid check digit counts. Ordinary number pairs stay. The limits are in the README of pii-guard.
- A dash variant works as the hyphen. A 6-digit and a 4-digit number with an en dash between them and a bad check digit is now an `id`.
- The mask replaces the full original text of the number, and the invisible characters go with it. Each form of one number gets the same token.
- The output hook of pii-guard turns each tab in the JSON text of a tool result back into a tab. Before, it did not see a number with a tab.
- reg-check and house-rules hold the same copy of `devkit_privacy`.

### pii-guard 0.5.2, reg-check 0.5.3, house-rules 0.9.1: a decorator in a diff is not an email

- The email check wants a letter, a digit or an underscore before the `@`. Before, a decorator on a changed line of a diff, such as `+@pytest.mark`, counted as an email. The output hook of pii-guard reads the edit diff of a Bash command, so it gave a false alarm. An email on a changed line still counts. reg-check and house-rules hold the same copy of `devkit_privacy`.

### reg-check and eval-kit: three fixes for an app at stage build

- reg-check: the code checks do not read the folder `.claude`. A copy of the app code in a session worktree under `.claude/worktrees` no longer gives a FAIL row, such as GDPR-10.
- reg-check: PDL-01 and AIA-04 look for the name in the setting `audit_call` of `devkit.toml`. Before, they looked for the fixed name `AuditWriter`.
- eval-kit: a threshold that fails on one split fails the run. `Overall` shows FAIL, `Failed thresholds` gives the metric with the split name, such as `pass_k (dev)`, and the exit code is 1.

### team-build 0.7.0: a default mode for deliver requests

- team-build: a deliver request runs with devkit. The skill `team-run` picks the mode first. The words of the owner win. If the owner names no mode, the new command `python -m devkit_tasks mode` gives the default from the key `mode` of the `[team]` table in `devkit.toml`.
- The values are `team`, `solo` and `role`. `team` is the default when the key is not there, so a deliver request runs the delivery team. `solo` opts out of the team agents, and `role` opts in to the role team. A bad value or an unknown key exits 2.
- The default changes from solo mode to team mode. The owner can still ask for solo mode with "solo", "alone" or "in this session".
- This repo sets `mode = "team"` in `devkit.toml`.

### house-rules 0.9.0: a small drift surface in the docs

- New lint `lint_drift` (`make lint-drift`): DR-01 a line cite in words and DR-02 a `path:N` cite without `#hash`. A line number moves with each edit, so a doc cites a symbol. `[lints] drift_skip` names the dated records. `make check` of this repo runs it, and `docs/devkit.mk` has the target.
- `rules/writing.md` has the new part "Facts": one home for each fact, and a symbol cite. The session rules stay under 10000 characters.
- `lint_style` exits 2 when `ste_level = 2` has no `ste_vocab`. Before, level 2 with no vocabulary added no check and gave no message. The README tells how to fill `ste_keep` for domain words.

### house-rules 0.9.0: no reference to other repositories

- The migration page `docs/migration.md` and the run-2 task log are removed. The design cards and the decision records name no source repository.
- house-rules: `lint_general` now also scans `docs/delivery/`. Its message names a project-specific word.

### house-rules 0.9.0: the root TODO.md heading

- `lint_structure` FS-04 accepts any `# TODO: <name>` heading in the root `TODO.md`. Before, it wanted the name of the clone folder. A git worktree with another folder name failed, and a clone with the repo name passed. A feature folder still needs `# TODO: <folder>`.

### house-rules 0.9.0, reg-check 0.5.2: a test gate with a CPU time budget, and front matter in the rendered regulation docs

- house-rules: new module `devkit_lints.time_budget`. It runs one command and fails when the CPU time of its processes is over `--cpu`, or its wall time is over `--wall`. A busy machine makes the wall time longer, but it does not change the CPU time much.
- This repo: `make test` runs the tests on `TEST_WORKERS` (6) workers in `time_budget`. `TEST_CPU_BUDGET` (180 s) replaces the wall-time budget `TEST_BUDGET` (30 s), and `TEST_WALL_CEILING` (120 s) stops a hang. Two tests that measured wall time now measure CPU time.
- reg-check: the templates of the README and `examples/demo.md` of each regulation skill have a front matter block of kind `generated`. `make skills-render` writes it, so these 24 files are off the `[frontmatter] exempt` list. `devkit_context find` shows them only with `--records`.

### house-rules 0.9.0, team-build 0.6.0: scoped context

- house-rules: new package `devkit_context` with the commands `find`, `for`, `validate`, `tags`, `check`, `stamp`, `restore` and `new-feature`. Run `python3 -m devkit_context --help`. The commands print paths, codes, counts and front matter values, never a line of a file body.
- house-rules: new skills `frontmatter`, `feature-folder` and `context`. New lints `lint_frontmatter` (FB-01 to FB-07) and `lint_context` (CX-01 to CX-04), and the structure codes FS-08 to FS-14. Each check is off until its table exists in `devkit.toml`: `[frontmatter]`, `[context]`, or the new keys of `[structure]`.
- house-rules: the rule text has a part "Context layers", and a hook gives the folder `AGENTS.md` for the first edit in a feature folder. The `reviewer` flags a record that a change cites as a rule, and a document with CV-04 that a change cites without a note.
- team-build: the task card has a `reads` list from `devkit_context for`. Each builder reads it first and runs `find` for more. Each answer gives `pack_reads`, `extra_reads` and `stale_cited`, and a run gives `needed_read_share`. `qa` runs `validate` and `check`. The workflows take `contextRoot`, the folder of `house-rules`.
- team-build: the `designer`, the `engineering-manager` and the `product-manager` get the `Bash` tool. The Bash hook lets them run only the read commands of `devkit_context`. The profile template has a part "Context".
- This repo uses the parts: `devkit.toml` has `[frontmatter]`, `[context]` and `file_table = true`. Each Markdown file that is not exempt has a front matter block, and the root `AGENTS.md` has the layer table. `make check` runs `make lint-context`.
- New eval case `team-card-has-reads`. An eval scaffold can copy a `devkit_*` package of a plugin, and the snapshot records each copy as one entry.

### pii-guard 0.5.1, reg-check 0.5.1, house-rules 0.8.1: check-privacy finds reg-check, and type-hooks skips empty folders

- `check-privacy` in the plugin form finds an installed `reg-check` next to its own plugin. It looks in this repo layout and in the plugin cache layout, and runs the GDPR step from that source folder. Before, the step printed `skipped: reg-check not installed` when `reg-check` was installed. The skip line stays when `reg-check` is not found. reg-check and house-rules hold the same copy of `devkit_privacy`.
- `make type-hooks` checks only a `scripts` folder that holds a `.py` file. A folder with only a cache, from a removed plugin, does not stop the gate now. The mypy cache of each plugin goes to the root `.mypy_cache/type-hooks/<plugin>`.

### house-rules 0.8.0: verify and ste in a user project

- `verify`: the default commands are the lints of the plugin, such as `python3 -m devkit_lints.lint_style`. They need no Makefile. The command runs them with the plugin source on the Python path. The old defaults were make targets that a user project does not have.
- `verify`: `full` has no default. Without it, `--all` runs each default lint once, and the report ends with `Left: the project tests did not run`. Set the project test command in `[verify] python` and `full`. This repo sets its make targets there.
- `ste_check` reads `[lints] ste_glossary` from `devkit.toml`. Before, only `lint_style` read it.
- New key `[lints] ste_keep`: words that keep their meaning in the project. The Simplified Technical English (STE) check gives no "do not use" finding for them. The `ste` skill lists such words under "Words to keep" and does not replace them.
- New eval cases `verify-no-project-gate` and `ste-fix-keep-domain-words`.

### house-rules, team-build: the acceptance key and the evidence page

- house-rules: `test-intent` reads the key `[evidence] acceptance`. The default is `{app}/spec/acceptance.yaml`.
- house-rules: the evidence page has no "Verify rows" section now. `devkit_lints.evidence` has no `--app` option now.
- team-build: the stop callback has the name `logAdd`. It runs the log command of the profile, as before.

### Evals, install path and manifests

- Evals: each eval scaffold is a Python file `scaffold.py` now. The repo has no shell files. `skill_lint` checks this, and a test runs each scaffold.
- Each skill has an eval case that grades its output, or is in the list `[skills] trigger_only` of `devkit.toml`. `skill_lint` checks this.
- New eval cases check the commands, the output and the refusals of 9 skills. New negative and confusion cases for reg-check.
- A grader that forbids a tool must name a tool that the case allows. A case that says "change no file" and allows Bash has a grader for a shell write.
- `eval_table --record` adds one row for each run to a record file. New target `make eval-record`.
- Each skill names the plugin form `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`. `skill_lint` checks this. The plugin code needs no install.
- `skill_lint` checks that `marketplace.json` and each `plugin.json` have the same version and description.
- `make check` prints a warning when it skips the secret scan.
- New file `docs/devkit.mk`: the optional make targets that the skills name, for a project that uses the kit.

### Skill steps in code

- house-rules: new command `devkit_lints.verify` and target `make verify-changed`. It maps the changed files to checks, runs them and prints the report of the `verify` skill. The `[verify]` table of `devkit.toml` sets the commands.
- house-rules: `slice_check --budget` prints the slice budget. `slice_check --plan <file>` finds faults in a slice plan file, with the codes PL-01 to PL-10.
- house-rules: new command `devkit_lints.red_green_report` and target `make red-green`. It prints the red and green lines of one requirement from the test record.
- house-rules: `ste_check --suggest` gives the profile and the vocabularies of a file. `ste_commit --amend-check` checks that an amend of `HEAD` is safe.
- reg-check: new command `devkit_regcheck review`. It runs the router, all declared documents and the drift check, and prints one report.
- reg-check: new command `devkit_regcheck answer`. It writes a review answer with a pinned line hash. It never writes the sign-off.
- reg-check: the router checks that each cited evidence file and line exist. A field with bad evidence counts as `unknown`.
- pii-guard: new command `devkit_privacy.check` and target `make privacy-check`. It runs the 4 privacy checks and prints one table of counts.
- team-build: new package `devkit_tasks` with the commands `next`, `changed`, `check`, `done` and `block`. Solo mode of the `team-run` skill runs them.
- The skills `verify`, `slice-plan`, `build-step`, `ste`, `compliance-review`, `reg-review`, `reg-router`, `check-privacy` and `team-run` run these commands. Each skill has an example that a test compares with the command output.

### All plugins: each plugin runs alone

- Each plugin with a `src/` folder runs from its own folder: `PYTHONPATH=<plugin>/src python3 -m devkit_<package>` needs no sibling plugin. `reg-check`, `house-rules` and `eval-kit` hold byte-equal copies of `devkit_config`, and `reg-check` and `house-rules` also hold `devkit_privacy`. The source stays in `pii-guard` ([ADR 0004](docs/adr/0004-each-plugin-runs-alone.md)).
- New lint `shared_copies` and target `make lint-shared`, in `make check`. Codes SC-01 to SC-04: a file is missing from a copy, differs, is extra, or a plugin imports a shared package and has no copy.
- New test `test_run_alone`: it copies one plugin folder to a temporary folder. It imports each module and runs `--help` of each command, with no other plugin on the path.
- mypy, pytest and coverage skip the copies, so each shared module is checked and counted once.

### All plugins: skill folders

- Each skill folder has a `README.md`, a `references` folder and an `examples` folder. The README has the headings "What it does", "Commands", "Code", "Evals" and "Limits". The `Code` table names the modules of the skill and their tests.
- `skill_lint` fails a skill folder that does not follow this layout. It fails a `Code` table path that does not exist. It also fails a module that a command in `SKILL.md` names and the table does not list.
- `devkit_regcheck.skills` also renders the `README.md` and `examples/demo.md` of the 12 regulation skills.
- Tests run the command of each example on a synthetic fixture and compare the output with the example file. This applies to the 12 regulation skills and to `reg-router`, `reg-review`, `compliance-review`, `check-privacy` and `ste`.

### house-rules 0.6.0

- `lint_code` counts each docstring as a comment: module, class, function and attribute docstrings. The last line gives the count of comments, of docstrings and of docstring lines. A file that does not parse exits 2.
- New lint `lint_structure` and target `make lint-structure`, in `make check`. Each feature folder has an `AGENTS.md`, a `TODO.md` and tests. Each `TODO.md` has an `AGENTS.md` next to it. Codes FS-01 to FS-07.
- New `devkit.toml` table `[structure]` with the keys `roots`, `fixed` and `tests`.
- `rules/working.md` section 5: no comments and no docstrings. A fact goes to the folder `AGENTS.md` or an ADR. An open item goes to the folder `TODO.md`. Runtime text goes in an explicit `description=` argument.
- `rules/working.md` section 6: feature folders and the shapes of `AGENTS.md` and `TODO.md`.
- The `build-step` skill and the `tester` and `reviewer` agents follow the new rules.
- The eval case `build-step-comments` also checks docstrings and the move of a fact to `AGENTS.md`.
- New eval case `build-step-feature-folder`: a new feature gets its `AGENTS.md`, `TODO.md` and tests.
- New eval case `build-step-runtime-description`: help text moves from `__doc__` to `description=`.
- New eval case `reviewer-docstring-and-folder`: the reviewer flags a docstring and a folder without docs.
- The `build-step` skill has step 5: a new feature folder gets its `AGENTS.md`, `TODO.md` and map row. `docs/rule-evals.md` records the eval rounds.
- New golden sets for `lint_code` and `lint_structure` in `tests/fixtures/lints/`, run in `make test`.
- `lint_structure` FS-06 skips a feature folder, because FS-01 already reports the missing `AGENTS.md`.

### team-build 0.5.0

- The `developer` and `worker` agents and the `team-run` skill forbid docstrings and give each new feature folder its `AGENTS.md` and `TODO.md`.
- New eval case `developer-feature-folder`.

### All plugins

- `pytest` does not collect the `evals` folders, so an eval fixture can hold its own tests.
- The kit code has no docstrings. Command help comes from an explicit `description=` argument.
- Each package folder under `plugins/*/src` has an `AGENTS.md` and a `TODO.md`. Each hook folder has an `AGENTS.md`.
