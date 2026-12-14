---
name: feature-folder
description: "Make a new feature folder or a new module, and keep the folder docs, the feature map and the import rules true. Use when asked to add a feature, a feature folder, a package or a module, or to check the folder docs (AGENTS.md file tables), the feature map or the import rules between features."
allowed-tools: Read, Glob, Grep, Bash(uv run python -m devkit_lints.lint_structure*), Bash(PYTHONPATH=* python3 -m devkit_lints.lint_structure*), Bash(uv run python -m devkit_context*), Bash(PYTHONPATH=* python3 -m devkit_context*)
---

# feature-folder

Code makes each feature folder and checks the folder docs, the feature map and the imports. The model writes the text of the rows.

## Steps

1. For a new feature, run `devkit_context new-feature <root>/<name> --description "<one sentence>."` in the form of the Commands part. The name is lower-case snake case. Do not make the folder or its files by hand.
2. After `new-feature`, write the text of the Why part in the new AGENTS.md. Change the Imports cell of the new row in the feature map when the feature imports a different feature. Do not change the front matter block.
3. For a new module in a feature folder, write the module and its test. In the same change, add one row for the module to the file table of the folder AGENTS.md, under the head `| File | What it holds |`.
4. A feature imports only the features that its row in the feature map names in the Imports column. Import the package of a different feature, not one of its submodules. When a feature needs a new import, add the name to its Imports cell first.
5. After each change, run the lint `lint_structure` in the form of the Commands part. Copy its last line into the answer. The change is not done before the lint prints 0 problems.
6. To check the folders, run the lint `lint_structure`. Copy each finding line as the lint printed it. Fix the file table, the feature map or the import of each finding, then run the lint again.

## Commands

- Run `uv run python -m devkit_lints.lint_structure`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.lint_structure`.
- Run `uv run python -m devkit_context`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_context`.

## References and examples

- [references/contract.md](references/contract.md): The contract of one feature folder.
- [examples/lint-structure.md](examples/lint-structure.md): an example run.
- [examples/devkit-context.md](examples/devkit-context.md): an example run.

## Limits

- The checks FS-08 to FS-14 are off until `devkit.toml` `[structure]` sets `file_table`, `feature_map`, `imports`, `public`, `banned` or `only_at`.
- The lint reads the imports with the Python `ast` module. It does not run the code. A folder with no Python file gets the file table, the feature map and the banned path checks only.
- The command `devkit_context new-feature` refuses a folder that exists, a name that is not lower-case snake case and a root that is not in `[structure] roots`. Then no file changes.
