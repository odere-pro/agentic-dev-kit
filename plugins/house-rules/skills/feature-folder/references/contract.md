---
description: "A reference of the feature-folder skill: the contract of one feature folder."
tags: [reference, house-rules, skills]
timestamp: 2026-12-14T10:26:24Z
---

# The contract of one feature folder

A feature folder holds an AGENTS.md, a TODO.md, the marker file of `[structure] marker`, its code files and a `tests` folder. The How part of the AGENTS.md has a table with the head `| File | What it holds |`. The table has one row for each code file.

The AGENTS.md of the root folder has a table with the head `| Feature | What it does | Imports |`. The table has one row for each feature folder. The Imports cell names the features that the feature imports, or `none`.

| Code | Finding |
|---|---|
| FS-08 | A code file without a row in the file table, or a row without a file |
| FS-09 | A feature folder without a row in the feature map, or a row without a folder |
| FS-10 | An import of a feature that the map row does not name |
| FS-11 | A cycle in the feature map |
| FS-12 | An import of a submodule of a different feature |
| FS-13 | A file in a `tests` folder that is not a test file |
| FS-14 | A banned path, or a folder at a path that `only_at` does not allow |
