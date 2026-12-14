---
description: "An example of the check-privacy skill: the check on a small fixture."
tags: [example, pii-guard, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: the check on a small fixture

A test builds the fixture, runs the command and compares the output with this file. The fixture is a new git repo with one file. The file holds one synthetic phone number. The test sets `gitleaks` and `reg-check` as not installed, so the output does not depend on the machine.

```bash
uv run python -m devkit_privacy.check
```

Output:

```text
check-privacy
1 pii-scan   1
2 secrets    skipped: gitleaks not installed
3 hidden     0
4 gdpr       skipped: reg-check not installed
doc.md:1: phone
Result: 1 finding. This is not a compliance statement.
```

Exit code: 1.

The output names the file and the line. It never shows the value.
