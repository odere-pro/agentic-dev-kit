---
description: "An example of the feature-folder skill: new-feature makes a folder in a dry run."
tags: [example, house-rules, skills]
timestamp: 2026-12-14T10:26:24Z
---

# Example: `python3 -m devkit_context new-feature src/gamma --description Sends the daily report. --dry-run --root tests/fixtures/structure/good`

A test runs `python3 -m devkit_context new-feature src/gamma --description Sends the daily report. --dry-run --root tests/fixtures/structure/good` from the plugin folder. It compares the output with this page.

```text
src/AGENTS.md
src/gamma/AGENTS.md
src/gamma/TODO.md
src/gamma/__init__.py
src/gamma/tests/test_gamma.py
```

Exit code: 0.
