---
name: storybook-stories
description: "Write or change Storybook stories and their docs for a UI component: one story for each state, args, play functions, mocks and names. Use when asked to add a story, to cover a state or variant, or to document a component, and when a UI component is added or changed in a project that has a Storybook. Not for a story that fails."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(uv run python -m devkit_storybook.facts*), Bash(PYTHONPATH=* python3 -m devkit_storybook.facts*)
---

# storybook-stories

Write one story for each state that the component can reach, in the format of the project, and prove that each one shows something.

## Steps

1. Run the `facts` command on the project root. It prints the installed version, the framework, the built-in skills, the framework reference and the project rules.
2. Read each file that `project rules` names. A project rule wins over this skill and over the built-in skills.
3. If `record` says that the installed version is newer, read the live docs page that it names before you use a reference.
4. If `built-in skills` names a command, run `npx storybook skills write-stories` in the folder of the package. It gives the import, the play form and the rules for mocks. The installed Storybook wrote it, so it wins over a reference of this skill. If `version` says `not installed`, skip this step and say so, because `npx` then gets a different version.
5. Read the component and one story file next to it. Keep the format, the names and the helpers of that file.
6. List the states that the props and the code of the component can reach. Write one story for each state. Do not write a story that shows two states.
7. Give an interactive component a `play` function that asserts what the user sees. Take `canvas` and `userEvent` from the context of `play`, unless the project does it in a different way. Give each other story one assertion or one snapshot when the project has them, because a blank story passes a render test.
8. Read references/csf.md before you use an option that the project does not use yet. Read references/mocking.md for modules, network, providers and dates. Read the framework reference that `read` names, in `${CLAUDE_PLUGIN_ROOT}`.
9. Run the new stories with `npx storybook tools test run <file>`, or with the command of the project. Report the result.

## Commands

- Run `uv run python -m devkit_storybook.facts`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.facts`.
- Add the path of the project when it is not the current folder, such as `--root packages/ui`.

## References and examples

- [references/csf.md](references/csf.md): the story format and its options.
- [references/mocking.md](references/mocking.md): mocks for modules, network, providers and dates.
- [examples/facts.md](examples/facts.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- The skill allows only its Python commands without a question. `npx`, `npm` and the build need the permission of the user.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Do not change the component to make a story pass. Report the fault.
- Do not rewrite old stories to a new format, unless the owner asks.
