---
description: "An example of the verify skill: the commands for a change."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: the commands for a change

Three files changed in a synthetic project: a README, a source file and its test. The project has no `[verify]` table, so the command uses the default lints of the plugin. The command prints the commands and runs none of them.

```text
verify: 3 files changed (README.md, src/calc/tests/test_total.py, src/calc/total.py)
python3 -m devkit_lints.lint_code
python3 -m devkit_lints.lint_size
python3 -m devkit_lints.lint_tests
python3 -m devkit_lints.lint_style
python3 -m devkit_lints.lint_links
```

Exit code: 0.

A run of these commands ends with this line, because the project tests did not run:

```text
Left: the project tests did not run; set [verify] python and full in devkit.toml
```
