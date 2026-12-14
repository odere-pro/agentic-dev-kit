---
description: "An example of the gdpr skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# gdpr: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg gdpr --app app
```

Output:

```text
== app
PASS     GDPR-01  Regulations declared, each with a skill and requirements
PASS     GDPR-02  No PII outside synthetic data
PASS     GDPR-03  Gateway refuses unmasked PII
PASS     GDPR-04  Traces hold no content
PASS     GDPR-05  Audit lines are content-free
PASS     GDPR-06  Endpoints on the allowlist; OpenRouter zdr + no data collection
PASS     GDPR-07  No free text in log calls
REVIEW   GDPR-08  Can any output act without a person (send, reject, page)? Cite the code path.
REVIEW   GDPR-09  Is real data planned? If yes, is a DPIA named as a release gate in the product spec?
PASS     GDPR-10  Every model call goes through the gateway
PASS     GDPR-11  Each cloud route of a chain is zero-retention and denies data collection
PASS     GDPR-12  Each route of a chain is on the allowed hosts
regcheck: PASS 10, REVIEW 2; no violations found by these 10 checks.
```

Exit code: 0.
