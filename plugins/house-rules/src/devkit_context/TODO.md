---
description: "Open items of devkit_context."
tags: [todo, devkit_context]
timestamp: 2026-12-14T12:00:00Z
---

# TODO: devkit_context

**Bottom line:** 2 open items. Remove an item when it is done.

| Item | Why it is open | Who decides |
|---|---|---|
| The commands `find`, `for`, `validate`, `new-feature` and `check` | Parts B, C and D of the scoped context card add them | owner |
| A package cycle with `devkit_lints` | `devkit_lints` reads the parser here, and the commands here read the settings and the file list of `devkit_lints`. The import rules of part B find such a cycle | owner |
