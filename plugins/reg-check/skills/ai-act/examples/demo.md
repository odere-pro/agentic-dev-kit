---
description: "An example of the ai-act skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# ai-act: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg ai-act --app app
```

Output:

```text
== app
SKIP     AIA-01   no app code yet: findings carry source='ai'
REVIEW   AIA-02   Is every action (send, page, notify) behind a person's confirm?
SKIP     AIA-03   not building yet: eval thresholds required once the build starts
SKIP     AIA-04   no app code yet: each AI use writes an AuditEvent
PASS     AIA-05   Model heritage documented
PASS     AIA-06   Limits stated for users (AI literacy)
regcheck: PASS 2, REVIEW 1, SKIP 3; no violations found by these 2 checks.
```

Exit code: 0.
