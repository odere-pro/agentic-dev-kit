---
name: storybook-debug
description: "Find the cause of a Storybook fault from its symptom and correct it. Use when a canvas is blank, a story does not render, the Storybook dev server or build fails, a story test fails or is flaky, addons or versions conflict, styles are missing or wrong in Storybook, or the static build differs from dev."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(uv run python -m devkit_storybook.facts*), Bash(PYTHONPATH=* python3 -m devkit_storybook.facts*)
---

# storybook-debug

Start from the symptom, find the layer that broke, prove the cause, and only then change a file.

## Steps

1. Run the `facts` command on the project root. It prints the installed version, the framework, the built-in skills, the framework reference and the project rules. A `mismatch` line is a first suspect.
2. Read each file that `project rules` names. A project rule wins over this skill and over the built-in skills.
3. If `record` says that the installed version is newer, read the live docs page that it names before you use a reference.
4. Write the symptom in one sentence: what you see, where (dev, static build or test), and since which change. Read the exact error text.
5. Reproduce it with the smallest command: one story in the browser, `npx vitest run <file>` for a test, or `npx storybook build`. Plain Vitest prints the `Caused by` line that `storybook tools test run` leaves out.
6. Find the layer, from the outside in: packages, main file, preview file, addon, decorator, story, component. If all stories fail, look at the first four. If one story fails, look at the last two.
7. Look up the symptom in references/symptoms.md and an `SB_` code in references/error-codes.md. Read the framework reference that `read` names, in `${CLAUDE_PLUGIN_ROOT}`.
8. Prove the cause: undo or bypass that one part and see the symptom go away. If it stays, the cause is a different one. Go back to step 6.
9. Correct the cause with the smallest change. Do not delete a cache, raise a timeout or add a retry as the fix, unless you proved that it is the cause.
10. Run the command of step 5 again, then all story tests. Add a story or an assertion that fails with the old fault.

## Commands

- Run `uv run python -m devkit_storybook.facts`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.facts`.
- Add the path of the project when it is not the current folder, such as `--root packages/ui`.

## References and examples

- [references/symptoms.md](references/symptoms.md): the symptom table.
- [references/error-codes.md](references/error-codes.md): the `SB_` error codes.
- [examples/facts.md](examples/facts.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- The skill allows only its Python commands without a question. `npx`, `npm` and the build need the permission of the user.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- `storybook doctor` checks packages. It says that all is good when a story or the preview file is broken.
- If you cannot run the project, say which cause is likely and which check proves it. Do not call it proved.
