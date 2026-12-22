---
description: "The guide to the plugin storybook-kit: seven skills and three commands for work on a Storybook."
tags: [readme, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# storybook-kit

Bottom line: storybook-kit gives an agent 7 skills and 3 commands to build, test, debug, upgrade and extend a Storybook. The installed Storybook comes first, the project rules win, and each recorded fact has a source and a date.

## Skills

| Skill | Use it to |
|---|---|
| [`storybook-config`](skills/storybook-config/README.md) | Set up or configure a Storybook, and close the open items of its Guide page |
| [`storybook-stories`](skills/storybook-stories/README.md) | Write or change stories, docs pages and mocks |
| [`storybook-test`](skills/storybook-test/README.md) | Add interaction, accessibility and visual tests, and run them in CI |
| [`storybook-debug`](skills/storybook-debug/README.md) | Find the cause of a blank canvas, a failed build or a failed story test |
| [`storybook-audit`](skills/storybook-audit/README.md) | Review a Storybook and rank what to improve. It changes no file |
| [`storybook-migrate`](skills/storybook-migrate/README.md) | Move to a new version, check the result and roll back |
| [`storybook-extend`](skills/storybook-extend/README.md) | Add a toolbar, a decorator, a panel, a local addon or a preset |

## Commands

| Command | What it gives |
|---|---|
| `python3 -m devkit_storybook.facts` | The installed version, the framework, the addons, the mismatches, the reference to read and the project rules |
| `python3 -m devkit_storybook.audit` | Findings with a level and a place, and the open items of the Guide page |
| `python3 -m devkit_storybook.sources` | Each reference line with no source, and each source with no version or date |

Run each one with `PYTHONPATH=<plugin>/src`. They read files only. They start no Storybook and open no network.

## The order of authority

1. The rules of the project.
2. The instructions of the installed Storybook. From version 11, `npx storybook skills <id>` prints them for the installed version and framework.
3. The live docs, when the installed version is newer than the record.
4. The references of this plugin.

Storybook also has an official plugin and a Model Context Protocol (MCP) server. On 2026-12-22, the [built-in instructions](https://storybook.js.org/docs/ai/connect) had the names `setup`, `write-stories`, `test-stories`, `component-docs` and `ui-review`. This plugin calls them and copies none of them. It adds skills for faults, an audit, a rollback and local addons, and references for visual snapshots, CI and Astro. The skill names differ, so both plugins can be installed.

## Add the rules of a project

The skills read the project rules before they write. The `facts` command lists the files that it finds:

- `AGENTS.md` and `CLAUDE.md` in the project root and in the package.
- `AGENTS.md` in the `.storybook` folder.
- A project skill in `.claude/skills` or `.agents/skills` with a description that names stories or Storybook.
- Each path in the `[storybook]` table of `devkit.toml`:

```toml
[storybook]
rules = ["docs/story-rules.md"]
```

A project rule wins over a skill of this plugin. Write only what is different in the project, such as the title of a story, the required states or the test command.

## Keep the facts correct

- [`references/sources.toml`](references/sources.toml) holds each source once: address, version, read date and status. `how = "run"` means that a person or an agent saw the fact in a real Storybook of that version. The address is then the nearest page, and that page can say less.
- A fact in a reference cites its source, such as `[SB-101]`. `make lint-sources` fails on a fact with no source, and on a source with no version or date.
- `python3 -m devkit_storybook.sources --today <date> --max-age 180` lists the sources that are too old.
- When a new Storybook comes out, read the changed pages, correct the references, and set the new version in the `[record]` table.

## Evals

[docs/storybook-evals.md](docs/storybook-evals.md) holds the results with and without the skills, the cost and the limits.

## Limits

- The record is for Storybook 11.0.8. For an older or a newer version, the skill tells the agent which source to trust.
- `audit` finds patterns in text. It does not render a story. The checklist of `storybook-audit` holds the questions that need a person or a model.
- The references cover React, Svelte and Astro. For Vue, Angular, Web Components and others, the skills use the built-in instructions only.
