---
description: "A reference of the verify skill: checks of this kit for each kind of change."
tags: [reference, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Checks of this kit for each kind of change

These are the defaults of `devkit_lints.verify`. Each default is a lint of this plugin. The command runs it with the plugin source on the Python path, so a project needs no Makefile and no install.

A project sets its own commands in the `[verify]` table of `devkit.toml`. Keys: `python`, `test`, `markdown`, `skill`, `data` (lists of commands) and `full` (one command).

| Kind (key) | Default command | What it runs |
|---|---|---|
| Python source (`python`) | `python3 -m devkit_lints.lint_code`, `python3 -m devkit_lints.lint_size` | Comments and docstrings, module size and complexity |
| Test files (`test`) | `python3 -m devkit_lints.lint_tests` | Determinism and requirement IDs |
| Markdown (`markdown`) | `python3 -m devkit_lints.lint_style`, `python3 -m devkit_lints.lint_links` | Simplified Technical English and links |
| Skills, agents or eval cases (`skill`) | `python3 -m devkit_lints.skill_lint` | Skill, agent and eval consistency |
| Data or fixtures (`data`) | `python3 -m devkit_privacy.scan` | PII-shaped strings outside synthetic data |
| Before a commit (`full`) | none | The project gate, such as `make check` |

The plugin cannot know the test command of a project. Add it to `python` and set `full`, for example:

```toml
[verify]
python = ["make test", "python3 -m devkit_lints.lint_code", "python3 -m devkit_lints.lint_size"]
full = "make check"
```

Without `full`, the option `--all` runs each default command once. The report then ends with `Left: the project tests did not run; set [verify] python and full in devkit.toml`.
