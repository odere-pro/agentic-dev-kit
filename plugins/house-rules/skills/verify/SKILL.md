---
name: verify
description: "Prove work before reporting it done: map the changed files to checks, run them and report in one fixed shape. Use before saying a task is finished, when a check fails, or when asked if the repo is green."
allowed-tools: Read, Bash(git status*), Bash(git diff*), Bash(make verify-changed*), Bash(make check*), Bash(uv run python -m devkit_lints.verify*), Bash(PYTHONPATH=* python3 -m devkit_lints.verify*)
---

# verify

Run the checks that match the change. The command picks them, runs each one once and prints the report.

## Steps

1. Run `make verify-changed` if the Makefile has it. Else run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.verify`.
2. To see the commands first, add `--list`. The command runs nothing then.
3. Before a commit, run `make verify-changed ARGS=--all`. This runs the `full` command of `[verify]`. Without it, it runs each default lint once.
4. Copy the report. Do not edit a line of it.
5. If a line starts with `FAIL`, fix the cause and run the command again.

The command reads `[verify]` in `devkit.toml`. A project sets its own commands there. The defaults are the lints of this plugin, listed in [references/checks.md](references/checks.md). They need no Makefile.

The defaults do not run the project tests. A `Left:` line that says so is not a pass: tell the owner to set `[verify] python` and `full`. For plugin code, add the import lint (`lint-imports`) to `[verify] python`.

## Report shape

```text
verify: <files changed>
PASS <command> (<tail>)
FAIL <command>: <path:line message>
Left: <what is not done, or "nothing">
```

Exit code 0 means all checks passed. Exit code 1 means a check failed. Exit code 2 means a bad setting or a git error.

## Limits

- Never write "passed" without a run. Show the report.
- A failed check stays in the report. Fix the cause and run it again.
- Do not skip a check to get a green result.
- A change counts as verified when an outcome test covers it.
