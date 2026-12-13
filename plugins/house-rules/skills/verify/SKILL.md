---
name: verify
description: "Prove work before reporting it done: map the changed files to checks, run them and report in one fixed shape. Use before saying a task is finished, when a check fails, or when asked if the repo is green."
allowed-tools: Read, Glob, Grep, Bash(git status*), Bash(git diff*), Bash(make *), Bash(uv run *)
---

# verify

Run the checks that match the change. Print each command and the tail of its output. Report in the shape below.

## Which check

Use the project commands from its `AGENTS.md` or `Makefile`. If a name is not there, use the closest tool of the stack.

| Changed | Run |
|---|---|
| Python source | The test suite, the linter and the type checker |
| Test files | The test lint for determinism and requirement IDs |
| Plugin Python code or a `hooks.json` file | The import lint (`lint-imports`) and the coverage floor for each module (`coverage-files`), if the Makefile has them |
| Markdown | The style or docs check |
| Prompts, data, logs or model settings | The regulation or privacy check, and the evals |
| Before a commit | The full gate |

Start with `git status` and `git diff --stat`. They show which row applies.

## Report shape

```text
verify: <files changed>
PASS <command> (<tail>)
FAIL <command>: <path:line message>
Left: <what is not done, or "nothing">
```

## Limits

- Never write "passed" without a run. Show the command and its tail.
- A failed check stays in the report. Fix the cause and run it again.
- Do not skip a check to get a green result.
- A change counts as verified when an outcome test covers it.
