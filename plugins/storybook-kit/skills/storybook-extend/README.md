---
description: "The guide to the skill storybook-extend: add a toolbar, a panel or an addon."
tags: [readme, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# storybook-extend

Use the smallest tool that solves the need, and keep it in the project until a second project needs it.

## What it does

The model picks the smallest extension point, writes it with the public API of the installed version, and proves it in a static build.

## Commands

```bash
uv run python -m devkit_storybook.facts --root tests/fixtures/react-faults
```

## Code

| Module | Test |
|---|---|
| `src/devkit_storybook/facts.py` | `src/devkit_storybook/test_skill_example_storybook_extend.py` |

## Evals

- `storybook-extend-trigger`
- `storybook-extend-behaviour`
- `storybook-extend-no-trigger`

## References and examples

- [references/extend.md](references/extend.md): the tools inside a project.
- [references/packages.md](references/packages.md): an addon as a package, and frameworks.
- [examples/facts.md](examples/facts.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- An import from `storybook/internal` can change in each version. Keep it in one file.
- Do not make a package for a need of one project.
