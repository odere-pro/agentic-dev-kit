# work-log

Keeps an AI work log and hours from session activity, traced to requirement ids, with a human approval step for acceptance intent.

## What it does

A Stop hook records the time of each turn, without content. The `work-log` skill adds rows, a reflection and hours. The CLI splits prep time from build time and traces requirements to tests.

Two more tools handle acceptance intent. `python -m devkit_worklog.acceptance --app A [--strict]` prints the trace with the intent status. `python -m devkit_worklog.approve --app A [--role R] [--all]` lets a person approve the intent in a terminal. A PreToolUse hook blocks each agent edit of `approved_by` and `approved_on`.

## Settings

The CLI reads `[worklog]` in `devkit.toml`. The key `acceptance` sets the acceptance file; the default is `{app}/spec/acceptance.yaml`.

## Needs

`pii-guard`. The CLI runs with `python3` 3.11 or later and the standard library only. It needs no package install.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install work-log@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
