# The slice budget

The budget is in `devkit.toml`, table `[slice]`.

| Key | Default | Meaning |
|---|---|---|
| `lines` | 300 | The maximum of production lines in one slice |
| `ids` | 1 | The maximum of requirement IDs in one slice |
| `plan` | `out/slice-plan.md` | The path of the plan file |

| Counts as a production line | Does not count |
|---|---|
| A changed line of source code | Tests |
| | Docs |
| | Lock files |
| | Data files |

A line `slice-override: slice <N> <reason>` in the plan file passes the line estimate of slice N. The size check of the change accepts any `slice-override:` line with a reason. Use it only when the owner agrees.
