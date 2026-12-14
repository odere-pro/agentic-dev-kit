---
description: "An example of the hslf-fs skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# hslf-fs: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg hslf-fs --app app
```

Output:

```text
== app
PASS     HSLF-01  Audit code writes each configured audit field
SKIP     HSLF-02  no app code yet: the audit call sits in a finally block
PASS     HSLF-03  Audit fields include the model that answered
REVIEW   HSLF-04  Who reviews the audit log, how often, and where is that written down? Cite the runbook.
REVIEW   HSLF-05  How long are audit lines kept, and who sets the period? Cite the config or the policy.
regcheck: PASS 2, REVIEW 2, SKIP 1; no violations found by these 2 checks.
```

Exit code: 0.
