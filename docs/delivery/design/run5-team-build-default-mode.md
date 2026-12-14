---
description: "Design card: devkit.toml sets the default mode of team-run for a deliver request."
tags: [design, docs]
timestamp: 2026-12-14T09:00:00Z
---

# Design card: run 5, team-build default mode

Bottom line: a deliver request runs with devkit. The key `mode` of the `[team]` table in `devkit.toml` sets the default mode: `team`, `solo` or `role`. Without the key, the mode is `team`. The words of the owner override it. Stream folder: `plugins/team-build`.

## Requirements

| ID | Must |
|---|---|
| TB-39 | `python -m devkit_tasks mode` prints `mode: <value> (<source>)`. The value comes from the key `mode` of the `[team]` table in `devkit.toml` under `--root`. Without the file, the table or the key, the value is `team`. A value other than `solo`, `team` or `role`, an unknown key in `[team]`, a `team` value that is not a table, or a file that does not parse exits 2. The skill `team-run` runs the command for each deliver request in which the owner names no mode |

## Decisions

- The setting is in `devkit.toml`, because each plugin of the kit reads its project settings from that file. The marketplace manifest holds no project settings.
- The default is `team`, because the owner wants the delivery team for each deliver request. A team uses more tokens, so a project can opt out with `solo`.
- TB-39 replaces the default of TB-07 and TB-19. Solo mode stays, and the owner can ask for it with "solo", "alone" or "in this session".
- Code reads the setting, so the model does not parse the file. The command is read-only.
- `role` still needs a profile path. The skill asks the owner for it, as before.
