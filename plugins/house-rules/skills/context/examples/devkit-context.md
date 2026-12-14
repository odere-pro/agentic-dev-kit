---
description: "An example of the context skill: the pack of one change in the good fixture."
tags: [example, house-rules, skills]
timestamp: 2026-12-14T10:23:29Z
---

# Example: `python3 -m devkit_context for src/alpha/one.py --root tests/fixtures/context/good`

A test runs `python3 -m devkit_context for src/alpha/one.py --root tests/fixtures/context/good` from the plugin folder. It compares the output with this page.

```text
L0 AGENTS.md agents 19 "The hard rules of the fixture project."
L2 src/alpha/AGENTS.md agents 19 "Rules of the alpha feature."
L2 src/AGENTS.md agents 20 "The feature root of the fixture."
L2 src/alpha/TODO.md todo 13 "Open items of alpha."
L2 src/beta/AGENTS.md agents 19 "Rules of the beta feature."
L3 docs/design/alpha.md design 13 "The design of the order interface."
L3 docs/adr/0001-one-store.md adr 13 "Keep the orders in one store."
for: 7 rows, 116 lines, 0 not loaded
```

Exit code: 0.
