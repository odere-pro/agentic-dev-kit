---
name: storybook-config
description: "Set up Storybook in a project or change its configuration: framework, builder, addons, themes, viewports, docs addon, autodocs, MDX pages, monorepo and publish. Use when asked to add or install Storybook, to edit .storybook/main or preview, to add a theme switch or docs pages, to deploy a Storybook, or to finish the open items of its Guide page. Not for one story, and not for a version change."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(uv run python -m devkit_storybook.facts*), Bash(PYTHONPATH=* python3 -m devkit_storybook.facts*), Bash(uv run python -m devkit_storybook.audit*), Bash(PYTHONPATH=* python3 -m devkit_storybook.audit*)
---

# storybook-config

Set up or change the Storybook configuration, with the options of the installed version.

## Steps

1. Run the `facts` command on the project root. It prints the installed version, the framework, the built-in skills, the framework reference and the project rules. If it finds no Storybook, run `npm create storybook@latest` with the package manager of the project, and then run `facts` again.
2. Read each file that `project rules` names. A project rule wins over this skill and over the built-in skills.
3. If `record` says that the installed version is newer, read the live docs page that it names before you use a reference.
4. If `built-in skills` names a command, run `npx storybook skills setup` in the folder of the package. It prints the steps for this framework. The installed Storybook wrote it, so it wins over a reference of this skill. If `version` says `not installed`, skip this step and say so, because `npx` then gets a different version.
5. Read the framework reference that `read` names, in `${CLAUDE_PLUGIN_ROOT}`. For options of main and preview, read references/config.md. For themes, docs and publish, read references/themes-docs-publish.md.
6. For the open items of the Guide page, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.audit` and close each `guide: open` line that the owner asked for.
7. Add an addon with `npx storybook add <addon>`. It installs the version that fits and edits main.
8. Change the smallest file that solves the request. Keep the options that you do not know.
9. Prove it: run `npx storybook build` and the story tests. Report the exit codes. If a tool is not installed, say so and do not claim a pass.

## Commands

- Run `uv run python -m devkit_storybook.facts`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.facts`.
- Run `uv run python -m devkit_storybook.audit`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.audit`.
- Add the path of the project when it is not the current folder, such as `--root packages/ui`.

## References and examples

- [references/config.md](references/config.md): the options of main and preview.
- [references/themes-docs-publish.md](references/themes-docs-publish.md): themes, docs pages and publishing.
- [examples/facts.md](examples/facts.md): an example run.
- [examples/audit.md](examples/audit.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- The skill allows only its Python commands without a question. `npx`, `npm` and the build need the permission of the user.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- Ask before you add a paid service or a new dependency that the owner did not name.
- A change of the major version is the job of `storybook-migrate`.
