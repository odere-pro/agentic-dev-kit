---
description: "A reference of the dataset skill: who can change each eval file."
tags: [reference, eval-kit, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Who can change each eval file

| File or part | Owner | The agent can |
|---|---|---|
| The generator and its test | Agent | Write and change them |
| Files in `data/synthetic/` | Generator | Make them again from the seed |
| A case with `split: dev` in `cases.yaml` | Agent | Add it |
| A label that the owner wrote | Owner | Read it only |
| `thresholds.yaml` | Owner | Read it only |
| A case with `split: test` | Owner | Read it only. A changed digest stops the eval |
| The freeze of the test split | Owner | Nothing. The owner runs `labels freeze` |
