---
name: storybook-migrate
description: "Upgrade Storybook to a new version and take it through the breaking changes: order of majors, automigrations, codemods, manual changes, check and rollback. Use when asked to upgrade, update or migrate Storybook, to move from version 8, 9 or 10 to 11, or to correct code that uses an option that a new Storybook version removed."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(uv run python -m devkit_storybook.facts*), Bash(PYTHONPATH=* python3 -m devkit_storybook.facts*), Bash(uv run python -m devkit_storybook.audit*), Bash(PYTHONPATH=* python3 -m devkit_storybook.audit*)
---

# storybook-migrate

Upgrade one major at a time from a clean commit, prove each step, and keep a way back.

## Steps

1. Run the `facts` command on the project root. It prints the installed version, the framework, the built-in skills, the framework reference and the project rules.
2. Read each file that `project rules` names. A project rule wins over this skill and over the built-in skills.
3. Check that Git is clean. If it is not, stop and ask. The rollback needs a clean commit.
4. Run the story tests and the build before the upgrade. Write the counts.
5. Read references/upgrade-11.md for the minimum versions, the blockers and the order. Read the page that `record` names when the target is newer than the record.
6. Check that a community framework or addon supports the target: read its peer versions with `npm view <package> peerDependencies`, and its changelog.
7. Run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.audit --only upgrade`. Keep the list.
8. Run `npx storybook@<target> upgrade` for the next major. It also adds agent skills and a part in `AGENTS.md`. Tell the owner, and keep the text of the project.
9. Correct by hand what is left in the audit list, with references/breaking-changes.md. Run the audit again until no `UP-` line is left.
10. Run the tests and the build again. Compare the counts with step 4. Look at one page of each group, because a removed option gives no error.
11. If the target is more than one major away, ask the owner for a commit of this major. Then do steps 8 to 10 again for the next one.
12. If the result is worse and the cause is not clear, go back. Run `git clean -nd`, show the list to the owner and wait for a yes. Then run `git restore .`, remove these new files, and install from the old lock file.

## Commands

- Run `uv run python -m devkit_storybook.facts`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.facts`.
- Run `uv run python -m devkit_storybook.audit`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.audit`.
- Add the path of the project when it is not the current folder, such as `--root packages/ui`.

## References and examples

- [references/upgrade-11.md](references/upgrade-11.md): the upgrade to 11.
- [references/breaking-changes.md](references/breaking-changes.md): what changed, with a search pattern for each change.
- [examples/facts.md](examples/facts.md): an example run.
- [examples/audit.md](examples/audit.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- The skill allows only its Python commands without a question. `npx`, `npm` and the build need the permission of the user.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Never skip a major version.
- Do not edit `.storybook/storybook.lock` by hand.
- Do not run `git clean -fd` before the owner sees the list of `git clean -nd`.
