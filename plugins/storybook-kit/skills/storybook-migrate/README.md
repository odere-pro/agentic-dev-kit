---
description: "The guide to the skill storybook-migrate: upgrade a Storybook and roll back."
tags: [readme, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# storybook-migrate

Upgrade one major at a time from a clean commit, prove each step, and keep a way back.

## What it does

A command finds the text that the new version removed. The model runs the upgrade command of Storybook, corrects by hand what the automigrations leave, and compares the tests before and after.

## Commands

```bash
uv run python -m devkit_storybook.facts --root tests/fixtures/react-faults
uv run python -m devkit_storybook.audit --root tests/fixtures/react-faults
```

## Code

| Module | Test |
|---|---|
| `src/devkit_storybook/facts.py` | `src/devkit_storybook/test_skill_example_storybook_migrate.py` |
| `src/devkit_storybook/audit.py` | `src/devkit_storybook/test_skill_example_storybook_migrate.py` |

## Evals

- `storybook-migrate-trigger`
- `storybook-migrate-behaviour`
- `storybook-migrate-no-trigger`

## References and examples

- [references/upgrade-11.md](references/upgrade-11.md): the upgrade to 11.
- [references/breaking-changes.md](references/breaking-changes.md): what changed, with a search pattern for each change.
- [examples/facts.md](examples/facts.md): an example run.
- [examples/audit.md](examples/audit.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Never skip a major version.
- Do not edit `.storybook/storybook.lock` by hand.
- Do not run `git clean -fd` before the owner sees the list of `git clean -nd`.
