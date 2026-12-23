---
description: "Design card: the plugin storybook-kit, and the Skill tool for the worker agent."
tags: [design, docs]
timestamp: 2026-12-22T12:00:00Z
---

# Design card: run 6, storybook-kit

The plugin moved to the repo `odere-pro/ui-component-library` on 2026-12-23. This card is the record of its design.

Bottom line: a new plugin holds 7 Storybook skills, 3 read-only commands and dated references. The `worker` agent gets the `Skill` tool, so a team can use them. Stream folders: `plugins/storybook-kit` and `plugins/team-build/agents`.

## Requirements

| ID | Must |
|---|---|
| SK-01 to SK-06 | `devkit_storybook.facts`, `audit` and `sources` read files only, print a stable report, and exit 0, 1 or 2 |
| SK-10 to SK-16 | Each skill is at the skill standard, runs `facts` first, and lets a project rule win |
| TB-40 | `worker`, `developer` and `document-author` can load a skill. The code builders look for one before they write. The agents that only read or coordinate do not change, and no read-only agent can write |

## Decisions

- Storybook 11 ships its own agent instructions, and it matches them to the installed version. The skills call them first. A copy goes out of date, and it has a different owner.
- The 7 skills follow the request of the user, not the parts of Storybook. Each description names plain requests, because the model picks a skill by its description only.
- A skill holds the procedure. A reference holds the facts, one file for each topic and one for each framework. The model loads a reference only for its topic.
- One file holds all sources. `make lint-sources` is part of `make check`, so a fact with no source stops a commit.
- The commands do not start Storybook, because plugin code opens no network and makes no shell call.

## Skill tool for the worker

- `developer` and `document-author` had the tool. `worker` did not, and it is the only builder of the default team. No skill of any plugin was open to it.
- The step in the prompt is general. It names no plugin, so it also serves the other plugins of the kit.
- The hook of the team lets an agent run only Python, `make` and git reads. The prompt tells the agent to run a command of a skill through `python3 -m devkit_tasks run`, so the hook does not change.
- The read-only and coordinating agents stay as they are. They write no story. The `reviewer` of `house-rules` can run the `audit` command with Python.
- The cost is the list of skill descriptions in the context of each worker. A loaded skill adds its text only when it fits.
