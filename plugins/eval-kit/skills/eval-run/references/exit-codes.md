---
description: "A reference of the eval-run skill: exit codes and output files."
tags: [reference, eval-kit, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Exit codes and output files

| Exit code | Meaning |
|---|---|
| 0 | All thresholds pass |
| 1 | One threshold failed or had no data |
| 2 | The run did not start: a missing option, an unknown chain or an empty key variable |

| Run | Results file | Calls file |
|---|---|---|
| `--model <ref>` | `<app>/eval/RESULTS.md` | `<app>/eval/calls.jsonl` |
| `--chain <n>` | `<app>/eval/RESULTS.chain-<n>.md` | `<app>/eval/calls.chain-<n>.jsonl` |

A calls file holds numbers only: tokens and latency. It holds no prompt and no answer.
