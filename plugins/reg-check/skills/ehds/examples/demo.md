---
description: "An example of the ehds skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# ehds: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg ehds --app app
```

Output:

```text
== app
SKIP     EHDS-01  no app code yet: read FHIR with fhir.resources
REVIEW   EHDS-02  Would the product write AuditEvent to the EHR log, not only its own file?
REVIEW   EHDS-03  Does the feature only show data the user can already see?
regcheck: REVIEW 2, SKIP 1; no violations found by these 0 checks.
```

Exit code: 0.
