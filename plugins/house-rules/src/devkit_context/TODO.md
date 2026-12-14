---
description: "Open items of devkit_context."
tags: [todo, devkit_context]
timestamp: 2026-12-14T12:00:00Z
---

# TODO: devkit_context

**Bottom line:** 4 open items. Remove an item when it is done.

| Item | Why it is open | Who decides |
|---|---|---|
| The command `new-feature` | Part B of the scoped context card adds it in a parallel change | owner |
| A package cycle with `devkit_lints` | `devkit_lints` reads the parser here, and the commands here read the settings and the file list of `devkit_lints`. The import rules of part B find such a cycle | owner |
| Move the feature map parser and add the file table check to `validate` | `pack.feature_map` is a private copy until `devkit_lints.structure_tables.feature_map` exists. Then `pack.py` imports it, and `validate` of an `AGENTS.md` also runs `file_table_problems` (CT-09) | owner |
| The rule text names `python3 -m devkit_context`, which works only where the package is on the path | A `PYTHONPATH` line with the plugin path puts the session rules near the limit of 10 000 characters. The skill gives the plugin form | owner |
