---
description: "The guide to the reg-review skill of reg-check."
tags: [readme, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# reg-review

Answers the open review rows of a regulation check from the files that they name.

## What it does

Code lists the open rows and finds each stale answer. The model reads the named files. The `answer` command checks the rule, the cited line and the text, pins the line with a hash and writes the row. A person signs off.

## Commands

```bash
uv run python -m devkit_regcheck --reg all --app <app>
uv run python -m devkit_regcheck answer --app <app> --rule <ID> --cite <file:line> --text "<answer>"
uv run python -m devkit_regcheck drift --app <app>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/answer.py` | `src/devkit_regcheck/test_answer.py` |
| `src/devkit_regcheck/drift.py` | `src/devkit_regcheck/test_drift.py` |

## Evals

- `reg-review-trigger`
- `reg-review-behaviour`

## References and examples

- [references/answers-file.md](references/answers-file.md) gives the shape of an answer row and the drift rules.
- [examples/demo.md](examples/demo.md) shows the `answer` command and the drift output on a copy of the demo app.

## Limits

The model writes the answer text. Code checks the rule, the file and the line, but not that the answer is true. A person confirms each row and fills the sign-off cell.
