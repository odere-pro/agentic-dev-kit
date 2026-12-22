---
name: storybook-test
description: "Run and extend the tests of a Storybook: story tests in Vitest, interaction, accessibility, visual snapshots, coverage, CI and speed. Use when asked to test stories, to add accessibility checks or screenshot tests to a Storybook, to run its tests in CI, or to make them faster. Not for the cause of one failed or flaky test."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(uv run python -m devkit_storybook.facts*), Bash(PYTHONPATH=* python3 -m devkit_storybook.facts*)
---

# storybook-test

Run the story tests, and add the kind of test that is missing, so that a broken story fails.

## Steps

1. Run the `facts` command on the project root. It prints the installed version, the framework, the built-in skills, the framework reference and the project rules.
2. Read each file that `project rules` names. A project rule wins over this skill and over the built-in skills.
3. If `record` says that the installed version is newer, read the live docs page that it names before you use a reference.
4. If `built-in skills` names a command, run `npx storybook skills test-stories` in the folder of the package. It gives the command that runs the tests and says how to read the result. The installed Storybook wrote it, so it wins over a reference of this skill. If `version` says `not installed`, skip this step and say so, because `npx` then gets a different version.
5. Run the story tests first, so that you know the state before your change.
6. For setup, interaction, accessibility and coverage, read references/story-tests.md. For screenshots, CI and speed, read references/visual-ci.md.
7. Add the test that the owner asked for. Assert what a user sees, not the inner parts of the component.
8. Prove that the new test can fail: break the component once, see the test fail, and restore the component.
9. Report the command, the exit code and the counts. List the checks that did not run.

## Commands

- Run `uv run python -m devkit_storybook.facts`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.facts`.
- Add the path of the project when it is not the current folder, such as `--root packages/ui`.

## References and examples

- [references/story-tests.md](references/story-tests.md): story tests, accessibility and coverage.
- [references/visual-ci.md](references/visual-ci.md): screenshots, CI, speed and sharding.
- [examples/facts.md](examples/facts.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- The skill allows only its Python commands without a question. `npx`, `npm` and the build need the permission of the user.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Do not lower the accessibility level and do not skip a story to get a green result.
- Do not accept a new snapshot image that nobody looked at.
- Ask before you add a paid service.
