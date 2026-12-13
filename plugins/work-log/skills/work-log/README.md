# work-log

Keeps the AI work log and the hours up to date.

## What it does

Code records the time, stores each row, traces requirements to tests and writes the page. The model gives the facts of each main step. A person writes the reflection and approves the test intent.

## Commands

```bash
uv run devkit-worklog status --app <app>
uv run devkit-worklog add --app <app> --ref <ID> --task "..." --minutes <n>
uv run devkit-worklog render --app <app>
uv run python -m devkit_worklog.acceptance --app <app>
uv run python -m devkit_worklog.approve --app <app>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_worklog/__main__.py` | `src/devkit_worklog/test_worklog.py` |
| `src/devkit_worklog/store.py` | `src/devkit_worklog/test_store.py` |
| `src/devkit_worklog/acceptance.py` | `src/devkit_worklog/test_acceptance.py` |
| `src/devkit_worklog/approve.py` | `src/devkit_worklog/test_approve.py` |
| `src/devkit_worklog/trace.py` | `src/devkit_worklog/test_trace.py` |

## Evals

- `work-log-trigger`
- `work-log-behaviour`

## References and examples

- [references/fields.md](references/fields.md) lists the fields of one row.
- [examples/status.md](examples/status.md) shows one row and the status output.

## Limits

The model gives the text of each row. No code checks that the text is true. The approve command needs a terminal and a person.
