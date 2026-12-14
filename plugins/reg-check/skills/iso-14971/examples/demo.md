---
description: "An example of the iso-14971 skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# iso-14971: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg iso-14971 --app app
```

Output:

```text
== app
PASS     ISO14971-01 Each hazard has a control and a test
PASS     ISO14971-02 Each named test exists
REVIEW   ISO14971-03 Who accepted the residual risk of each hazard, and where is that recorded? Cite the file.
REVIEW   ISO14971-04 Is the hazard list reviewed when a model or prompt changes? Cite the step.
regcheck: PASS 2, REVIEW 2; no violations found by these 2 checks.
```

Exit code: 0.
