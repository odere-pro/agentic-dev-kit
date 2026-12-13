# The answers file

The path is the key `answers` in `devkit.toml`, table `[regcheck]`. The default is `<app>/docs/reg-review.md`.

| Part of a row | Rule |
|---|---|
| Rule ID | One row for each rule |
| Answer | 20 characters or more. A shorter answer stays `REVIEW` |
| Citation | `file:line`. Add `#hash` to pin the text of the line |
| Sign-off | The name of a person and a date. An agent does not write it |

| Drift status | Meaning |
|---|---|
| fresh | The cited file and line exist, and a pinned hash is the same |
| stale | The file or the line is gone, or the pinned line changed |
| uncited | The answer has no `file:line` |

Get a hash from the function `line_hash` in `devkit_regcheck.drift`. The drift command exits 1 when one answer is stale.
