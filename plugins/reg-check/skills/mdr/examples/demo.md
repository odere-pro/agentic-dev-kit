---
description: "An example of the mdr skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# mdr: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg mdr --app app
```

Output:

```text
== app
PASS     MDR-01   Intended purpose declared, medical_purpose false
PASS     MDR-02   No diagnosis, test or treatment advice in prompts or code
PASS     MDR-03   Prompts versioned (SOUP under configuration control)
REVIEW   MDR-04   If a finding may show a device fault, does the spec route it to QA/RA?
REVIEW   MDR-05   Is every hazard in the project's hazard list backed by a test or eval case in this app?
regcheck: PASS 3, REVIEW 2; no violations found by these 3 checks.
```

Exit code: 0.
