---
description: "An example of the owasp-llm skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# owasp-llm: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg owasp-llm --app app
```

Output:

```text
== app
PASS     OWASP-01 No tools in a model call
PASS     OWASP-02 Output schema forbids extra fields
PASS     OWASP-03 One eval case has the tag injection
PASS     OWASP-04 No key-shaped string in a prompt file
REVIEW   OWASP-05 Which code checks each model answer before a screen or a record uses it? Cite file:line.
REVIEW   OWASP-06 Where are input size and call count limited? Cite file:line.
regcheck: PASS 4, REVIEW 2; no violations found by these 4 checks.
```

Exit code: 0.
