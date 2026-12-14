---
description: "An example of the reg-router skill: the router on the demo app."
tags: [example, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: the router on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck route --root plugins/reg-check/tests/fixtures/demo --app app
```

The output before the proposed regulations file:

```text
== app
document         mark              reason
gdpr             applies           the app handles personal or health data
gdpr Art 28, 44  applies           a cloud model sees the data: processor contract and transfer rules
pdl              applies           Swedish patient data
mdr              if scope changes  no medical purpose; stays in scope-guard mode
ai-act           applies           a model output reaches people
ehds             limited           a feature inside an EHR is not the EHR system
nis2             applies           unknown: incident_signal
hslf-fs          applies           Swedish patient data
osl              applies           Swedish patient data
iec-62304        if scope changes  no medical purpose; stays in scope-guard mode
iso-14971        limited           no medical purpose; a hazard list is still good practice
iec-62366        applies           clinician user: automation bias is a use error
owasp-llm        applies           a model reads untrusted text
missing: none
```

Exit code: 0.
