# Changelog

This file lists the changes of each plugin release. The owner sets the tags.

## Not released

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
