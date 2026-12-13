# verify

Proves work before a report says that it is done.

## What it does

The model reads the changed files, picks the checks that match, runs them and reports in one fixed shape. Each check is a project command.

## Commands

```bash
git status
git diff --stat
make check
```

## Code

No code.

## Evals

- `verify-trigger`

## References and examples

- [references/checks.md](references/checks.md) maps a kind of change to the checks of this kit.
- [examples/report.md](examples/report.md) shows a report with one failed check.

## Limits

No code maps the changed files to the checks. The model reads the table. A project with other tools must name them in its `AGENTS.md` or `Makefile`.
