---
description: "Design card: team-build adds the 6-agent role team beside the delivery team."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: run 2, team-build

Bottom line: team-build adds the 6-agent role team beside the delivery team. Each role agent reads the project profile first and holds no project word. Stream folder: `plugins/team-build`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| TB-09 | Agents `product-manager` (opus), `engineering-manager` (opus), `developer` (sonnet), `document-author` (sonnet), `qa` (haiku), `privacy-officer` (opus). Names have no `team-` prefix |
| TB-10 | Step 1 of each role agent: read the `PROFILE.md` that the request names. Project facts come from the profile only |
| TB-11 | `product-manager`, `engineering-manager`, `qa` and `privacy-officer` have no Write or Edit tool. Each agent returns JSON of 30 lines or less with a `handover` field |
| TB-12 | No agent holds "GP", "clinic", "assessors", "bank data", a project name or a case-study word |
| TB-13 | `skills/team-run/references/PROFILE.md` is a template: audience, lanes (lane, gate command), gates, red lines (line, proof command), cut order, never-cut line, product sources, design sources, frozen files, log command |
| TB-14 | `workflows/team-build.js` from the case-study `.claude/workflows/team-build.js` at `d916220`. Args `tasks` and `profile` are required. A missing arg ends the run with status `error` before any agent call. No default app |
| TB-15 | The workflow calls `team-build:<agent>` and the shared agents `reg-check:compliance-officer`, `house-rules:reviewer`, `house-rules:tester`. The audience comes from the profile |
| TB-16 | 2 owner stops: "after the plan" and "before the close". A named person in `args.approvals` passes a stop. Else the run ends "waiting for owner: <stop>" |
| TB-17 | A passed stop runs the profile's log command. An empty log command skips the step |
| TB-18 | `workflows/stop.mjs` exports the stop functions. `team-build.js` holds the same functions inline. `stop.test.mjs` tests `stop.mjs` and fails when the 2 texts differ |
| TB-19 | Skill `team-run`: solo is the default. "Team mode" runs the delivery team with `deliver.js`. "Role team" runs `team-build.js` only on request and asks for the profile path |
| TB-20 | `plugin.json` sets version 0.3.0 and `"workflows": ["./workflows/deliver.js", "./workflows/team-build.js"]`. Helpers and tests use `.mjs` and do not load as workflows |
| TB-21 | Each new agent and the role-team mode have an eval case. `README.md` lists 2 teams, 3 workflow files and the shared agents |
| TB-22 | `developer`, `worker` and `team-run` forbid comments and docstrings in code. Each names 3 ways out for an old comment: do the work, move the text to the folder `AGENTS.md` or an ADR, add a `TODO.md` item with an owner or a ticket. Runtime text goes in an explicit `description=` argument |
| TB-31 | `developer`, `worker` and `team-run` say: a new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change, and a fact or an open item goes there, not into code |

## Docs check (TB-20)

The Claude Code plugin reference (code.claude.com, plugins reference, 2026-12-08) lists `workflows/` as a default plugin folder for `.js` workflow files. The `workflows` manifest key replaces that scan. Thus the plugin loads the 2 workflows by name, and `team-run` names them. The README also gives the script path for the Workflow tool, for a Claude Code version that does not list them.

## Interfaces

- Sources: the case-study `.claude/agents/{product-manager,engineering-manager,developer,document-author,qa}.md`, `.claude/workflows/{team-build.js,stop.js,stop.test.js}` at `d916220`. Read `~/.claude/agents/team-*.md` for the profile approach; do not change them.
- `privacy-officer` comes from `~/.claude/agents/team-privacy-officer.md`. Its trigger names "personal data", not a data kind of one project.
- Removal of the 7 `~/.claude/agents/team-*.md` copies is an owner step after release. This run does not touch `~/.claude`.
- Node tests use `node:test`, fake `agent` and fake `args`. No network, no timer, no random value.

## Acceptance

- `uv run pytest plugins/team-build -q`
- `node --test plugins/team-build/workflows/`
- `uv run python -m devkit_lints.skill_lint --root plugins/team-build`
- `claude plugin validate plugins/team-build`
- `! grep -rnIwE 'GP|clinic|assessors|bank data' plugins/team-build/agents`

## Integrate step adds

- `marketplace.json`: team-build version 0.3.0; description names the delivery team, the role team and the solo default.
- `Makefile`: no change (`test-workflows` runs `node --test plugins/team-build/workflows/`).
- `docs/migration.md`: rows for the 6 role agents, `team-build.js` and `stop.js`.
- `pyproject.toml`, `devkit.toml`: no change.
