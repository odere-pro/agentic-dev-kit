---
description: "The guide to the verify skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# verify

Proves work before a report says that it is done.

## What it does

A command reads the changed files and sorts each path into a kind: Python source, test file, Markdown, skill, agent or eval file, and data. It maps each kind to the commands of the `[verify]` table in `devkit.toml`. The defaults are the lints of this plugin, so a project without a Makefile can run them. It runs each distinct command once and prints the report. The model copies the report.

## Commands

```bash
make verify-changed
make verify-changed ARGS=--list
make verify-changed ARGS=--all
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/verify.py` | `src/devkit_lints/test_verify.py` |
| `src/devkit_lints/changed_files.py` | `src/devkit_lints/test_changed_files.py` |
| `src/devkit_lints/settings.py` | `src/devkit_lints/test_verify.py` |

## Evals

- `verify-trigger`
- `verify-behaviour`
- `verify-no-project-gate`
- `verify-no-trigger`

## References and examples

- [references/checks.md](references/checks.md) gives the default commands for each kind of change.
- [examples/report.md](examples/report.md) shows a report with one failed check.
- [examples/list.md](examples/list.md) shows the output of `--list` on a synthetic change.

## Limits

The command sorts files by path and suffix only. A file with no kind has no check, and the report points at the full gate. A project with other tools sets them in `[verify]`.
