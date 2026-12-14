---
description: "An example of the feature-folder skill: lint_structure on the bad fixture."
tags: [example, house-rules, skills]
timestamp: 2026-12-14T10:26:24Z
---

# Example: `python3 -m devkit_lints.lint_structure --root tests/fixtures/structure/bad`

A test runs `python3 -m devkit_lints.lint_structure --root tests/fixtures/structure/bad` from the plugin folder. It compares the output with this page.

```text
src/alpha/AGENTS.md: FS-08 one.py has no row in the file table
src/alpha/AGENTS.md: FS-08 the file table names gone.py, which does not exist
src/beta: FS-13 tests/helpers.py is in a tests folder but is not a test file
src/AGENTS.md: FS-09 the feature delta has no row in the feature map
src/AGENTS.md: FS-09 the feature map names gamma, which is not a feature folder
src/AGENTS.md: FS-11 a cycle in the feature map: alpha, beta
src/alpha/one.py:1: FS-12 imports beta.two, a submodule of beta; import the package beta
src/beta/two.py:1: FS-10 imports delta, which the feature map row of beta does not name
build: FS-14 a banned path
src/alpha/docs: FS-14 a folder docs that may sit only at docs
lint-structure: 10 problems in 3 feature folders
```

Exit code: 1.
