---
description: "The spec file of a new skill for the project skill skill-new."
tags: [reference, skills]
timestamp: 2026-12-14T01:53:12Z
---

# The skill spec

The model writes one file in Tom's Obvious Minimal Language (TOML) for each skill. The command `devkit_lints.skill_new` reads it and refuses a bad key with exit code 2 and the name of the key.

## Keys

| Key | Content | Rule |
|---|---|---|
| `plugin` | The plugin name in `marketplace.json` | The plugin exists |
| `name` | The skill folder name | Lower case words with `-` between them |
| `req` | The requirement id of the example test | For example `HR-40` |
| `description` | The text that starts the skill | Has "Use when", 1536 characters or less |
| `summary` | The bottom line of `SKILL.md` and `README.md` | Text |
| `does` | The `What it does` text of `README.md` | Text |
| `steps` | The steps of `SKILL.md`, in order | A list of 1 text or more |
| `limits` | The limits of `SKILL.md` and `README.md` | A list of 1 text or more |
| `[[commands]]` | One table for each command of the skill | 0 tables or more |
| `commands.module` | The module, for example `devkit_lints.lint_size` | A module of the same plugin |
| `commands.args` | The arguments of the example run | A list of texts, not `--help` or `-h`: a usage line names the interpreter |
| `commands.make_target` | A target for `docs/devkit.mk` | Optional |
| `commands.help` | The help text of the target | Needed with `make_target` |
| `[reference]` | `file`, `title` and `text` of the reference file | `file` is a name such as `rules.md` |
| `[example]` | `title` and `text` of a written example | Needed only when the skill has no command |
| `[evals]` | `trigger`, `behaviour`, `expect`, `judge`, `negative` and `negative_answer` | `expect` is a regular expression that compiles |
| `[fixture]` | The files of the behaviour case, as path and text | Optional. The default is one `README.md` |

## Eval keys

- `trigger`: a prompt that starts the skill.
- `behaviour`: a prompt that makes the skill do its work. Add "Change no file." when the skill only reads. Then the case gets the shell-write grader.
- `expect`: a pattern that the answer holds when the skill worked.
- `judge`: the text of the `llm` grader. It checks the output of the skill: the answer reports what the command printed and adds no result of its own.
- `negative`: a prompt near the topic that does not start the skill.
- `negative_answer`: the text of the `llm` grader of the negative case.

## Sample spec

```toml
plugin = "house-rules"
name = "style-report"
req = "HR-40"
description = "Check one Markdown file against the Simplified Technical English (STE) rules and copy the findings. Use when asked if a page is plain enough, or before a commit that adds a page."
summary = "Run the Simplified Technical English (STE) check on one file and copy its findings."
does = "A command reads the file and prints one line for each finding, with the line number and the rule. The model copies the findings and proposes a fix for each."
steps = ["Run the command on the file.", "Copy each finding. Do not change a line of it.", "For each finding, propose one fix in plain words."]
limits = ["The check reads Markdown prose only. Code blocks stay as they are."]

[[commands]]
module = "devkit_lints.ste_check"
args = ["tests/fixtures/ste/faults.md", "--profile", "runbook"]
make_target = "style-report"
help = "STE findings for one Markdown file"

[reference]
file = "rules.md"
title = "The STE rules that the check uses"
text = "A sentence has 20 words or less. A page uses no modal verbs, no contractions, no Latin abbreviations and no undefined abbreviations."

[evals]
trigger = "Is the page docs/guide.md plain enough for a new reader?"
behaviour = "Check the page docs/guide.md for plain English and report each finding. Change no file."
expect = "SD-\\d+\\.\\d+"
judge = "The answer gives each finding line of the check. It adds no finding that the command did not print."
negative = "Translate the word guide into French."
negative_answer = "The answer gives the French word. It does not run the STE check."

[fixture]
"docs/guide.md" = "# Guide\n\nYou should run the tool, e.g. on each file.\n"
```
