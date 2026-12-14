---
description: "An example of the slice-plan skill: the budget and the plan check."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: the budget and the plan check

The settings are 300 lines and 1 requirement ID. The first command prints the budget. The second command checks [plan.md](plan.md) and finds nothing.

```text
lines: 300
ids: 1
plan: out/slice-plan.md
source: devkit.toml [slice]
```

```text
slice-plan: ok (2 slices)
```

A plan with faults gets one line for each finding, in the form `file:line: code message`. The checker exits with code 1.
