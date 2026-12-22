---
description: "The guide to the skill storybook-debug: find the cause of a Storybook fault."
tags: [readme, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# storybook-debug

Start from the symptom, find the layer that broke, prove the cause, and only then change a file.

## What it does

The model reproduces the symptom with the smallest command, finds the layer that broke and proves the cause before the fix. The references hold a symptom table and the error codes.

## Commands

```bash
uv run python -m devkit_storybook.facts --root tests/fixtures/react-faults
```

## Code

| Module | Test |
|---|---|
| `src/devkit_storybook/facts.py` | `src/devkit_storybook/test_skill_example_storybook_debug.py` |

## Evals

- `storybook-debug-trigger`
- `storybook-debug-behaviour`
- `storybook-debug-no-trigger`

## References and examples

- [references/symptoms.md](references/symptoms.md): the symptom table.
- [references/error-codes.md](references/error-codes.md): the `SB_` error codes.
- [examples/facts.md](examples/facts.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- `storybook doctor` checks packages. It says that all is good when a story or the preview file is broken.
- If you cannot run the project, say which cause is likely and which check proves it. Do not call it proved.
