---
name: skill-new
description: "Make a new skill for a plugin of this marketplace, or bring an old skill up to the skill standard: SKILL.md, README.md, references, examples with real output and their test, and 3 eval cases. Use when asked to add, make, write, scaffold or upgrade a skill in plugins/, or when a skill-standard report shows a GAP."
allowed-tools: Read, Glob, Grep, Write, Bash(make skill-new*), Bash(make skill-standard*), Bash(make check*), Bash(uv run python -m devkit_lints.skill_new*), Bash(uv run python -m devkit_lints.skill_standard*)
---

# skill-new

Bottom line: the model writes a spec, and code writes the skill. Do not write the files of the skill by hand.

## Steps

1. Find the purpose of the skill and the words that start it. Write them in one description that has the words "Use when".
2. Find each step that code can do. Put each such step in a module with a test before you write the skill. The model keeps only the judgement. A skill with no code is the exception. Write the reason in its limits.
3. Write the spec to `out/<name>.toml`. The keys are in [references/spec.md](references/spec.md). Write each text in Simplified Technical English.
4. Run `make skill-new SPEC=out/<name>.toml ARGS=--dry-run`. Read the `PLAN` lines.
5. Run `make skill-new SPEC=out/<name>.toml`. The command writes each missing file, runs each example command and checks the skill.
6. If a line starts with `FAIL`, change the spec or the module, delete the files that the run wrote, and run step 5 again. Do not edit a written file to get a pass.
7. For an old skill, the command keeps each file that exists. It lists each gap as a `FAIL` line. Write the text of each gap by hand, then run `make skill-standard SKILL=<plugin>:<name>`.
8. Run `make check`. Copy the `skill-new` lines and the gate result as the commands printed them. Do not merge or shorten a line. State no fact that the output does not show.

## Report

Copy each line in full. Do not group the `WRITE` lines.

```text
<each line that make skill-new printed, in order>
<each line that make check printed>
Left: <what is not done, or "nothing">
```

## Limits

- The command writes into the plugin folder of the spec only, and into `docs/devkit.mk`.
- An example is real only when its command gives the same output on each run. Pick arguments that do not print dates, times or absolute paths.
- The eval cases are written, not run. A run costs tokens. The owner starts it.
- See [examples/run.md](examples/run.md) for a dry run.
