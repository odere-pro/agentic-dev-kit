---
name: storybook-audit
description: "Review an existing Storybook and rank what to improve, with evidence for each finding. Use when asked to review, audit, assess, clean up or improve a Storybook or its set of stories, or when asked what is missing in it. It reports first and changes files only after the owner picks findings."
allowed-tools: Read, Glob, Grep, Bash(uv run python -m devkit_storybook.facts*), Bash(PYTHONPATH=* python3 -m devkit_storybook.facts*), Bash(uv run python -m devkit_storybook.audit*), Bash(PYTHONPATH=* python3 -m devkit_storybook.audit*)
---

# storybook-audit

Give a ranked list of findings with evidence. Code finds the mechanical part, and the model judges the rest.

## Steps

1. Run the `facts` command on the project root. It prints the installed version, the framework, the built-in skills, the framework reference and the project rules.
2. Read each file that `project rules` names. A project rule wins over this skill and over the built-in skills.
3. If `record` says that the installed version is newer, read the live docs page that it names. An `UP-` rule can be too old for that version.
4. Run the `audit` command on the package. Copy its findings and its `guide` lines. Do not change the level of a finding without a reason.
5. Open each place that a finding names. Remove a finding that is wrong or that a project rule asks for, and say why.
6. Judge what the command cannot see with references/checklist.md. Read the stories of 3 components. Take the one with the most stories, the one with the fewest, and one with a form or a dialog.
7. If the packages are installed, run the story tests and `npx storybook doctor` once. Add what fails.
8. Rank the list: first what hides a fault, then what is missing, then what is old. Give each finding a path, the evidence, the effect and the smallest fix.
9. Stop and let the owner pick. Then correct one finding at a time with the skill that fits: `storybook-stories`, `storybook-test`, `storybook-config` or `storybook-migrate`.

## Commands

- Run `uv run python -m devkit_storybook.facts`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.facts`.
- Run `uv run python -m devkit_storybook.audit`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_storybook.audit`.
- Add the path of the project when it is not the current folder, such as `--root packages/ui`.

## References and examples

- [references/checklist.md](references/checklist.md): what the model judges.
- [examples/facts.md](examples/facts.md): an example run.
- [examples/audit.md](examples/audit.md): an example run.

## Limits

- Do not write facts about Storybook from memory. A model knows the versions before 11 best, and 11 removed many of their options.
- The skill allows only its Python commands without a question. `npx`, `npm` and the build need the permission of the user.
- A hook of an agent team can deny `npx`. Then run the same command as `<task commands> run '<command>'`, with the task commands of the prompt.
- A finding against a written project rule is not a finding. Name it as a question.
- The command reads text with patterns. It does not run the stories.
