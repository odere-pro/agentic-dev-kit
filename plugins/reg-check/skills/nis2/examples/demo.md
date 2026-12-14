---
description: "An example of the nis2 skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# nis2: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg nis2 --app app
```

Output:

```text
== app
SKIP     NIS2-01  no app code yet: a degraded path exists
PASS     NIS2-02  No secrets in code
PASS     NIS2-03  Suppliers controlled (models, endpoints)
REVIEW   NIS2-04  Is there a confirmed path from an alert to the incident process, or an outage runbook?
regcheck: PASS 2, REVIEW 1, SKIP 1; no violations found by these 2 checks.
```

Exit code: 0.
