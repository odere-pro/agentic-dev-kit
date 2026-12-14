---
description: "An example of the osl skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# osl: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg osl --app app
```

Output:

```text
== app
PASS     OSL-01   Traces hold no content
PASS     OSL-02   No variable in the message of a raise
REVIEW   OSL-03   Does each supplier that sees record text sit under a duty of secrecy? Cite the contract or the DPA.
regcheck: PASS 2, REVIEW 1; no violations found by these 2 checks.
```

Exit code: 0.
