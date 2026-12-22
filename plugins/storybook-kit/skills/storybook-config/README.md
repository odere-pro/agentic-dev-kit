---
description: "The guide to the skill storybook-config: set up and configure a Storybook."
tags: [readme, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# storybook-config

Set up or change the Storybook configuration, with the options of the installed version.

## What it does

The model reads the facts of the project first, then the instructions that the installed Storybook prints, then a dated reference. It changes the main and preview files, and proves the change with a build and the story tests.

## Commands

```bash
uv run python -m devkit_storybook.facts --root tests/fixtures/react-faults
uv run python -m devkit_storybook.audit --root tests/fixtures/react-faults
```

## Code

| Module | Test |
|---|---|
| `src/devkit_storybook/facts.py` | `src/devkit_storybook/test_skill_example_storybook_config.py` |
| `src/devkit_storybook/audit.py` | `src/devkit_storybook/test_skill_example_storybook_config.py` |

## Evals

- `storybook-config-trigger`
- `storybook-config-behaviour`
- `storybook-config-no-trigger`

## References and examples

- [references/config.md](references/config.md): the options of main and preview.
- [references/themes-docs-publish.md](references/themes-docs-publish.md): themes, docs pages and publishing.
- [examples/facts.md](examples/facts.md): an example run.
- [examples/audit.md](examples/audit.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Ask before you add a paid service or a new dependency that the owner did not name.
- A change of the major version is the job of `storybook-migrate`.
