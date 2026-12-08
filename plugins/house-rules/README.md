# house-rules

Standing rules for work with AI: code before model, outcome tests, determinism, Simplified Technical English. Injected at session start and enforced by lints.

## What it does

A SessionStart hook adds two rule files to the context. One says how to work: code before model, outcome tests, determinism. One says how to write: Simplified Technical English. Four lints check the mechanical part.

## Skills and agents

| Name | Kind | Use |
|---|---|---|
| `ste` | skill | Write, rewrite or audit text in Simplified Technical English |
| `build-step` | skill | Build one requirement: failing test first, smallest change, then `verify` |
| `verify` | skill | Run the checks for the changed files and report each command with its tail |
| `reviewer` | agent | Read a diff and return one JSON verdict. It never edits a file |
| `tester` | agent | Write tests only, each with a requirement ID, red first |

## Needs

None for the hook. The lints need the `agentic-dev-kit` Python package.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install house-rules@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
