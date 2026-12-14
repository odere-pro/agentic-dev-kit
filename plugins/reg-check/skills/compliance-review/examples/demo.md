---
description: "An example of the compliance-review skill: the review report on the demo app."
tags: [example, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: the review report on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck review --root plugins/reg-check/tests/fixtures/demo --app app
```

Output:

```text
compliance-review on app
fail: none
warn: none
review open: 20    stale: 0
not declared but applies: none
no violations found by these 34 checks
```

Exit code: 0.

The 20 open rows are `REVIEW` rows. A person or the `reg-review` skill answers them.

With `--strict`, the same run exits 1. Its last line is then `not passed: open review rows under --strict: 20`.
