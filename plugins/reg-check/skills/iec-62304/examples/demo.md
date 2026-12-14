---
description: "An example of the iec-62304 skill: the checker on the demo app, rendered from the rule registry."
tags: [generated, reg-check, skills]
timestamp: 2026-12-14T00:00:00Z
---

# iec-62304: example on the demo app

The command runs on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg iec-62304 --app app
```

Output:

```text
== app
PASS     IEC62304-01 Each model of each chain has a fixed id tag
PASS     IEC62304-02 A lock file pins the dependencies
PASS     IEC62304-03 Prompt files carry @vN
REVIEW   IEC62304-04 Which software safety class is set for this app, and who set it? Cite the file.
REVIEW   IEC62304-05 Where does a wrong or unsafe output get logged and followed up? Cite the process or the tracker.
regcheck: PASS 3, REVIEW 2; no violations found by these 3 checks.
```

Exit code: 0.
