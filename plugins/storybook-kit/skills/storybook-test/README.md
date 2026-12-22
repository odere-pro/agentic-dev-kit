---
description: "The guide to the skill storybook-test: add and run story tests."
tags: [readme, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# storybook-test

Run the story tests, and add the kind of test that is missing, so that a broken story fails.

## What it does

The model finds which kinds of test the Storybook has. It adds the missing kind that the owner asked for, with the options of the installed version, and shows that the new test can fail.

## Commands

```bash
uv run python -m devkit_storybook.facts --root tests/fixtures/react-faults
```

## Code

| Module | Test |
|---|---|
| `src/devkit_storybook/facts.py` | `src/devkit_storybook/test_skill_example_storybook_test.py` |

## Evals

- `storybook-test-trigger`
- `storybook-test-behaviour`
- `storybook-test-no-trigger`

## References and examples

- [references/story-tests.md](references/story-tests.md): story tests, accessibility and coverage.
- [references/visual-ci.md](references/visual-ci.md): screenshots, CI, speed and sharding.
- [examples/facts.md](examples/facts.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Do not lower the accessibility level and do not skip a story to get a green result.
- Do not accept a new snapshot image that nobody looked at.
- Ask before you add a paid service.
