# build-step

Builds one requirement the test-first way.

## What it does

The model finds the requirement, writes one failing outcome test, makes the smallest change and runs the `verify` skill. Lints check the comment rule, the folder rule and the import rule.

## Commands

```bash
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

## Evals

- `build-step-trigger`
- `build-step-comments`
- `build-step-feature-folder`
- `build-step-runtime-description`

## References and examples

- [references/outcome-test.md](references/outcome-test.md) says what an outcome test is.
- [examples/report.md](examples/report.md) shows a test and the report of one step.

## Limits

The skill builds one requirement in one step. It needs a requirement ID. The model writes the 2 proof lines of the report.
