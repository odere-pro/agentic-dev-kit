# team-run

Works a task file until no task is open.

## What it does

Solo mode is the default: the model does the tasks in order and runs the gate. Team mode and the role team run only on request. For them, a workflow script hands the tasks to the agents and reads pass or fail from exit codes.

## Commands

```bash
git rev-parse HEAD
git status --porcelain
node --test plugins/team-build/workflows/
```

## Code

| Module | Test |
|---|---|
| `../house-rules/src/devkit_lints/lint_code.py` | `../house-rules/src/devkit_lints/test_lint_code.py` |
| `../house-rules/src/devkit_lints/lint_structure.py` | `../house-rules/src/devkit_lints/test_lint_structure.py` |

## Evals

- `team-run-trigger`
- `role-team-trigger`
- `replan-trigger`

## References and examples

- [references/PROFILE.md](references/PROFILE.md) is the profile template of the role team.
- [examples/task-file.md](examples/task-file.md) shows a task file and a blocked task.

## Limits

Solo mode has no code of its own: the model finds a change, counts the fix rounds and writes the blocked file. The 2 lints in the table come from the `house-rules` plugin. The workflow scripts are JavaScript, in the folder `workflows`, with tests next to them.
