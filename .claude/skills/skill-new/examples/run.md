---
description: "An example dry run of the project skill skill-new on the sample spec."
tags: [example, skills]
timestamp: 2026-12-14T01:53:12Z
---

# Example: a dry run of the sample spec

The sample spec is in [../references/spec.md](../references/spec.md). The model saves it as `out/style-report.toml` and runs `make skill-new SPEC=out/style-report.toml ARGS=--dry-run`. The command writes nothing. A test runs it again and compares the output with this page.

```text
PLAN plugins/house-rules/evals/style-report-behaviour/case.yaml
PLAN plugins/house-rules/evals/style-report-behaviour/fixture/docs/guide.md
PLAN plugins/house-rules/evals/style-report-behaviour/graders/judge.md
PLAN plugins/house-rules/evals/style-report-behaviour/scaffold.py
PLAN plugins/house-rules/evals/style-report-no-trigger/graders/answer.md
PLAN plugins/house-rules/evals/style-report-no-trigger/graders/not-used.md
PLAN plugins/house-rules/evals/style-report-no-trigger/prompt.md
PLAN plugins/house-rules/evals/style-report-trigger/graders/used.md
PLAN plugins/house-rules/evals/style-report-trigger/prompt.md
PLAN plugins/house-rules/skills/style-report/README.md
PLAN plugins/house-rules/skills/style-report/SKILL.md
PLAN plugins/house-rules/skills/style-report/examples/ste-check.md
PLAN plugins/house-rules/skills/style-report/references/rules.md
PLAN plugins/house-rules/src/devkit_lints/test_skill_example_style_report.py
PLAN docs/devkit.mk
PLAN plugins/house-rules/src/devkit_lints/eval_scaffold_trees.json
skill-new: house-rules:style-report, 0 checks failed
```

Exit code: 0.

Without `--dry-run`, each `PLAN` line becomes a `WRITE` line. Then the command adds a `PASS` or `FAIL` line for each check.
