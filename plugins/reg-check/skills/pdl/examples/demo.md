---
description: "An example of the pdl skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# pdl: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg pdl --app app
```

Output:

```text
== app
SKIP     PDL-01   no app code yet: every patient read writes an AuditEvent
PASS     PDL-02   Audit fields allow log follow-up (user, subject_ref)
PASS     PDL-03   Prompts and traces stay confidential
REVIEW   PDL-04   Does any read use a service account or widen what the user can see?
regcheck: PASS 2, REVIEW 1, SKIP 1; no violations found by these 2 checks.
```

Exit code: 0.
