---
description: "A reference of the context skill: the layers, the pack and the codes."
tags: [reference, house-rules, skills]
timestamp: 2026-12-14T10:23:29Z
---

# The layers, the pack and the codes

L0 is the root `AGENTS.md`. L1 is the rule text of the plugins. L2 is the `AGENTS.md` of each folder from the changed file up to the root, and a `TODO.md` with open items. L3 is a spec or a design with the feature as a tag, or a document that a folder doc links. L4 is a skill.

The pack gives L0 first. Then L2 gives the folder of each path, then the parent folders up to the root. Then it gives the `AGENTS.md` of each feature in the `Imports` column of the feature map. L3 comes last. With `--req`, a document that states the ID comes first in L3. A linked document comes next, and then a tagged document.

| Code | Status | Finding |
|---|---|---|
| CV-01 | FAIL | A front matter finding |
| CV-02 | FAIL | A link to no file |
| CV-03 | FAIL | A path in backticks that does not exist |
| CV-04 | WARN | A named file is newer than the document |
| CV-05 | note | A record or a generated file |
| CV-06 | FAIL | A structure finding of an `AGENTS.md` |

A FAIL exits 1. A WARN exits 0, and 1 with `--strict`.
