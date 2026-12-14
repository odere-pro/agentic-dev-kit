---
description: "The guide to the project skill skill-new."
tags: [readme, skills]
timestamp: 2026-12-14T01:53:12Z
---

# skill-new

Makes a skill of this marketplace at the skill standard, or adds the missing parts to an old skill.

## What it does

The model writes a spec in Tom's Obvious Minimal Language (TOML): the words, the commands and the eval prompts. The command `devkit_lints.skill_new` writes each file of the standard from the spec. It runs each example command for its real output, and it writes the test that compares the example with a new run. Then it runs the skill-standard check and the Simplified Technical English (STE) check on the new skill. The command `devkit_lints.skill_standard` reports each skill that is not at the standard.

The standard for `plugins/<plugin>/skills/<name>/`:

| Part | Content |
|---|---|
| `SKILL.md` | `name`, `description` with "Use when", `allowed-tools` for each command form, the steps, the commands in 3 forms and the limits |
| `README.md` | The headings `What it does`, `Commands`, `Code`, `Evals`, `References and examples` and `Limits` |
| `references/` | 1 file or more with the rules that the steps use |
| `examples/` | 1 file or more with real output and the exit code |
| example test | `test_skill_example_<name>.py` next to the module, which runs the command again |
| evals | `<name>-trigger`, `<name>-behaviour` with a `scaffold.py` and `<name>-no-trigger`. The record of the new scaffold goes to `eval_scaffold_trees.json` |
| `docs/devkit.mk` | A target for each `make` target that the skill names |

## Commands

```bash
make skill-new SPEC=out/style-report.toml ARGS=--dry-run
make skill-new SPEC=out/style-report.toml
make skill-standard
make skill-standard SKILL=house-rules:verify
```

## Code

| Module | Test |
|---|---|
| `plugins/house-rules/src/devkit_lints/skill_new.py` | `plugins/house-rules/src/devkit_lints/test_skill_new.py` |
| `plugins/house-rules/src/devkit_lints/skill_spec.py` | `plugins/house-rules/src/devkit_lints/test_skill_spec.py` |
| `plugins/house-rules/src/devkit_lints/skill_render.py` | `plugins/house-rules/src/devkit_lints/test_skill_render.py` |
| `plugins/house-rules/src/devkit_lints/eval_render.py` | `plugins/house-rules/src/devkit_lints/test_skill_render.py` |
| `plugins/house-rules/src/devkit_lints/eval_graders.py` | `plugins/house-rules/src/devkit_lints/test_eval_graders.py` |
| `plugins/house-rules/src/devkit_lints/skill_standard.py` | `plugins/house-rules/src/devkit_lints/test_skill_standard.py` |
| `plugins/house-rules/src/devkit_lints/eval_snapshot.py` | `plugins/house-rules/src/devkit_lints/test_eval_scaffold_runs.py` |

`plugins/house-rules/src/devkit_lints/test_skill_new_project.py` checks this folder: the sample spec loads, the example equals a real dry run, and the eval cases follow the grader rules.

## Evals

- `skill-new-trigger`
- `skill-new-behaviour`: the scaffold makes a small marketplace. The graders check that the skill runs `skill_new` and `make check`, and reports the `OK` line. The scaffold copies the `devkit_lints` source into the workspace, because the eval sandbox blocks reads outside it. They also check that it writes no file in `plugins/` by hand, and claims no pass that the output does not show.
- `skill-new-no-trigger`

The cases are in `evals/` of this folder. They are not run by `make check`, because a run costs tokens.

## References and examples

- [references/spec.md](references/spec.md): each key of the spec, and a full sample spec.
- [examples/run.md](examples/run.md): the real output of a dry run of the sample spec.

## Limits

- The command does not write the words of the skill. A weak description gives a weak skill.
- The command never changes a file that exists. A gap in an old file stays a `FAIL` line until the model fixes the text.
- `make skills-lint`, and so `make check`, runs `skill_standard`. A skill with a gap stops the gate.
