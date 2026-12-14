---
description: "Design card: a small drift surface in the docs, with lint_drift, the level 2 guard of the style lint and the Facts rules."
tags: [design, docs]
timestamp: 2026-12-14T21:58:18Z
---

# Design card: a small drift surface in the docs

Bottom line: a doc names the home of a fact and does not copy it. `lint_drift` finds line cites without a hash, and Simplified Technical English (STE) level 2 refuses a run with no vocabulary.

## Why

A dogfood run in a project repo found the same faults again and again. The docs copied counts, line numbers and measured values from the code. Each edit of the code then made a doc false, and an agent that read the doc acted on the false fact. The project also turned on STE level 2 with no `ste_vocab`, and the lint then added no check without a message.

## Requirements

| ID | Must |
|---|---|
| HR-39 | `lint_drift` gives DR-01 for a line cite in words and DR-02 for a `path:N` cite without `#hash`, in prose and table rows, not in code blocks. `[lints] drift_skip` names the dated records that it skips. Exit 0, 1 or 2 |
| HR-40 | `lint_style` exits 2 when `ste_level` is 2 and `ste_vocab` is empty |
| HR-41 | `rules/writing.md` has the part "Facts": one home for each fact, and a symbol cite or a hashed line cite. The session rules stay under their limit of 10000 characters |

## Decisions

- **Symbol before hash.** A symbol cite survives each edit that keeps the name. A hashed line cite is for a review answer that must point at one line. `devkit_regcheck drift` already checks such a cite.
- **No opt-out line.** A dated record goes in `drift_skip` in `devkit.toml`, so one file in Git shows each exception.
- **Counts stay a rule, not a lint.** A count in prose has too many honest uses for a lint. The `TODO.md` count is safe, because FS-05 checks it.
