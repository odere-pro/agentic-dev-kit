---
description: "The guide to the feature-folder skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-14T10:26:24Z
---

# feature-folder

Code makes each feature folder and checks the folder docs, the feature map and the imports. The model writes the text of the rows.

## What it does

The command `devkit_context new-feature` makes a feature folder. The folder gets an AGENTS.md, a TODO.md with 0 open items, the marker file and one failing test with a requirement mark. The root AGENTS.md gets the row of the feature in the feature map. The lint `lint_structure` gives one line with a code FS-01 to FS-14 for each fault. The reference gives each code.

## Commands

```bash
uv run python -m devkit_lints.lint_structure --root tests/fixtures/structure/bad
uv run python -m devkit_context new-feature src/gamma --description Sends the daily report. --dry-run --root tests/fixtures/structure/good
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/lint_structure.py` | `src/devkit_lints/test_lint_structure.py` |
| `src/devkit_context/__main__.py` | `src/devkit_lints/test_skill_example_feature_folder.py` |

## Evals

- `feature-folder-trigger`
- `feature-folder-behaviour`
- `feature-folder-no-trigger`

## References and examples

- [references/contract.md](references/contract.md): The contract of one feature folder.
- [examples/lint-structure.md](examples/lint-structure.md): an example run.
- [examples/devkit-context.md](examples/devkit-context.md): an example run.

## Limits

- Each check FS-08 to FS-14 is off until `devkit.toml` `[structure]` turns it on: `file_table`, `feature_map`, `imports`, `public`, `tests_named`, `banned` or `only_at`.
- The lint reads the imports with the Python `ast` module. It does not run the code. A folder with no Python file gets the file table, the feature map and the banned path checks only.
- The lint does not see an import that a text value names, such as `importlib.import_module("x")` or `__import__("x")`.
- The command `devkit_context new-feature` refuses a folder that exists, a name that is not lower-case snake case and a root that is not in `[structure] roots`. Then no file changes.
