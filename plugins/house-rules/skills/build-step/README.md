---
description: "The guide to the build-step skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# build-step

Builds one requirement the test-first way.

## What it does

The model finds the requirement, writes one failing outcome test, makes the smallest change and runs the `verify` skill. A pytest plugin records the last two results of each test. A command prints the `RED` and `GREEN` lines of the requirement from that record. Lints check the comment rule, the folder rule and the import rule.

## Commands

```bash
uv run python -m pytest -p devkit_lints.red_green <test>
make red-green REQ=<ID> STAGE=red
make red-green REQ=<ID>
uv run python -m devkit_lints.lint_code
uv run python -m devkit_lints.lint_structure
uv run python -m devkit_lints.lint_imports
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/lint_code.py` | `src/devkit_lints/test_lint_code.py` |
| `src/devkit_lints/lint_structure.py` | `src/devkit_lints/test_lint_structure.py` |
| `src/devkit_lints/lint_imports.py` | `src/devkit_lints/test_lint_imports.py` |
| `src/devkit_lints/red_green.py` | `src/devkit_lints/test_red_green.py` |
| `src/devkit_lints/red_green_record.py` | `src/devkit_lints/test_red_green.py` |
| `src/devkit_lints/red_green_report.py` | `src/devkit_lints/test_red_green_report.py` |

## Evals

- `build-step-trigger`
- `build-step-comments`
- `build-step-feature-folder`
- `build-step-runtime-description`
- `build-step-no-trigger`

## References and examples

- [references/outcome-test.md](references/outcome-test.md) says what an outcome test is.
- [examples/report.md](examples/report.md) shows a test and the report of one step.
- [examples/record.md](examples/record.md) shows the output of the red and green command.

## Limits

The skill builds one requirement in one step. It needs a requirement ID. The command takes the `RED` and `GREEN` lines from the record of a test run with the plugin. A test run without the plugin leaves no record. The model writes the other lines of the report.
