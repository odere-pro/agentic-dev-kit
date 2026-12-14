---
description: "A reference of the reg-review skill: the answers file."
tags: [reference, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# The answers file

The path is the key `answers` in `devkit.toml`, table `[regcheck]`. The default is `<app>/docs/reg-review.md`.

| Part of a row | Rule |
|---|---|
| Rule ID | One row for each rule |
| Answer | 20 characters or more. A shorter answer stays `REVIEW` |
| Citation | `file:line#hash`. The `answer` command adds the hash that pins the text of the line |
| Sign-off | The name of a person and a date. The `answer` command leaves it empty. An agent does not write it |

| Drift status | Meaning |
|---|---|
| fresh | The cited file and line exist, and a pinned hash is the same |
| stale | The file or the line is gone, or the pinned line changed |
| uncited | The answer has no `file:line` |

Write a row with the command `uv run python -m devkit_regcheck answer --app <app> --rule <ID> --cite <file:line> --text "<answer>"`. The command replaces the row of the same rule.

It exits 2 and writes nothing for bad input. The output names the reason. Bad input is an unknown rule, a code rule that fails the build, a missing file or line, or a short text. The text must not hold the `|` character. The drift command exits 1 when one answer is stale.
