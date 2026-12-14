---
description: "An example of the iec-62366 skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# iec-62366: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg iec-62366 --app app
```

Output:

```text
== app
PASS     IEC62366-01 Output schema has evidence and source fields
PASS     IEC62366-02 No approved or compliant claim in app code
REVIEW   IEC62366-03 Which users tried the output screen, and where is the result recorded? Cite the file.
REVIEW   IEC62366-04 Which wrong uses of the screen are known (for example, trust without a check)? Cite the list.
regcheck: PASS 2, REVIEW 2; no violations found by these 2 checks.
```

Exit code: 0.
