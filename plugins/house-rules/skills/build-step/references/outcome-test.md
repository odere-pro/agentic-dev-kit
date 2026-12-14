---
description: "A reference of the build-step skill: the outcome test."
tags: [reference, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# The outcome test

An outcome test asserts what a caller observes. It runs the entry point from end to end.

| Do | Do not |
|---|---|
| Assert the output contract, the command result, the alert or the audit line | Assert a private helper or a call count |
| Use a fake model, a temporary file and a fixed clock | Use the network, a real model, `sleep` or unseeded randomness |
| Mark the test with `@pytest.mark.req("<ID>")` | Leave a test without a requirement ID |
| Add the failure outcomes: bad input, empty input, a tool that is down | Test only the good path |

Break the code one time and see the test fail. Then you can say that the test protects the requirement.

The full rules are in [working.md](../../../rules/working.md), sections 2 and 3.
