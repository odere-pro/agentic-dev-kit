---
description: "The template of the team profile: copy it to the plan folder of a project and fill each section."
tags: [reference, team-build, skills]
timestamp: 2026-12-08T05:25:40Z
---

# Team profile (template)

Bottom line: copy this file to the plan folder of your project and fill each section. Each role agent reads the copy first and takes every project fact from it.

## Audience

Name who uses the result and who judges it. One line each.

- Users:
- Judges:

## Lanes

One row for each lane. The gate command runs from the repo root and exits 0 when the lane is green.

| Lane | Builder agent | Gate command |
|---|---|---|
| code | developer | `<command>` |
| docs | document-author | `<command>` |
| qa | qa | `<command>` |

## Gates

List each check that must pass before a task closes. Give the command and the proof it leaves.

| Gate | Command | Proof |
|---|---|---|
| tests | `<command>` | exit code 0 |

## Red lines

One row for each line that no task can cross. The proof command exits 0 when the line holds.

| Line | Rule | Proof command |
|---|---|---|
| RL-1 | `<rule in one sentence>` | `<command>` |

## Cut order

List what to cut first when time runs out, from the first cut to the last.

1.
2.

## Never-cut line

Name what the team never cuts, even when time runs out.

## Product sources

List the files that state the product, the users and the scope. One path on each line.

## Design sources

List the files that state the design, the decisions and the hard rules. One path on each line.

## Context

Give the pack budget and the command of the pack. The engineering manager fills the `reads` list of each task with the pack command. Each builder reads that list first.

- Pack budget: 600 lines. Set the same value as `max_pack_lines` in the `[context]` table of `devkit.toml`.
- Pack command: `python3 -m devkit_context for <paths of the task> --req <ID>`
- Context command: `python3 -m devkit_context`

## Frozen files

List the files that no agent edits. One path or glob on each line.

## Log command

Give the command that records an owner approval or a finished step. The run adds the stop name as the last argument. Leave this section empty to skip logging.

```text
<command>
```
