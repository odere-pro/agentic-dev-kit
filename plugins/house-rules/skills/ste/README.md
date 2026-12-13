# ste

Writes, rewrites, audits or fixes software documentation in Simplified Technical English.

## What it does

The model picks one mode, one profile and at most 3 vocabularies, and writes the text. The checker finds 6 types of finding in Markdown, source comments and commit messages. The model fixes each finding and runs the checker again, at most 3 times.

## Commands

```bash
uv run python -m devkit_lints.ste_check <file> --profile <profile> --vocab <n,n,n>
uv run python -m devkit_lints.ste_check --commit-msg <file>
uv run python -m devkit_lints.ste_check --same-code <old> <new>
uv run python -m devkit_lints.ste_commit --range <a>..<b>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/ste_check.py` | `src/devkit_lints/test_ste_check.py` |
| `src/devkit_lints/ste_commit.py` | `src/devkit_lints/test_ste_commit.py` |
| `src/devkit_lints/ste_prose.py` | `src/devkit_lints/test_ste_prose.py` |
| `src/devkit_lints/ste_source.py` | `src/devkit_lints/test_ste_source.py` |
| `src/devkit_lints/ste_rules.py` | `src/devkit_lints/test_ste_skill.py` |

## Evals

- `ste-trigger`
- `ste-audit`
- `ste-fix-docs`
- `ste-fix-python`
- `ste-commit-amend`

## References and examples

- [references/rules.md](references/rules.md) is the full standard.
- [references/examples.md](references/examples.md) has before and after pairs for each profile.
- [examples/checker.md](examples/checker.md) shows the checker output on a file with faults.

## Limits

The checker finds 6 types of finding. The model checks the other rules. The full eval record is in [ste-evals.md](../../docs/ste-evals.md); the list above names 5 of the 23 cases.
