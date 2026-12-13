# Example: a task file and a blocked task

A task file has one row for each task. A task is done when each acceptance command exits with code 0.

```text
| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | Read the new document type | `app/src/app/reader.py` | `uv run pytest -k reader` | done |
| T2 | Show the new type in the report | `app/src/app/cli.py` | `uv run pytest -k report`; `make lint` | open |
```

After 2 fix rounds, a task that still fails goes to the blocked file:

```text
| id | command that fails | last output | rounds |
|---|---|---|---|
| T2 | `uv run pytest -k report` | 1 failed, assert "New type" in out | 2 |
```
