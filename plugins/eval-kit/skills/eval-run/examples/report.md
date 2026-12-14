---
description: "An example of the eval-run skill: the report of one chain run."
tags: [example, eval-kit, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: the report of one chain run

The numbers below are a sample. They do not come from a real run.

```text
eval-run my-app chain 1: exit 1
threshold recall >= 0.9: FAIL (0.84, 42 of 50)
threshold precision >= 0.95: PASS (0.97)
misses: 8
  case-014 answered by local/model-a: expected "missing", got "present"
  case-031 answered by cloud/model-b: task error TimeoutError
file: my-app/eval/RESULTS.chain-1.md
```
