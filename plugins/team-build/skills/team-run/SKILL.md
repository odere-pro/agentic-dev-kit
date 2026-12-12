---
name: team-run
description: "Work a task file until no task is open. Solo mode is the default: one session, tasks in order, then the gate. Use when asked to deliver, build out or finish the tasks in TASKS.md. Team mode and role team run only on request."
allowed-tools: Read, Glob, Grep, Write, Edit, Bash
---

# team-run

Bottom line: run the tasks alone, in order, then run the gate. Use the team only when the owner asks for it.

## Solo mode (default)

1. Read `TASKS.md`. Pick the first open task.
2. Read its design card. Write the tests first and see them fail.
3. Build the task. Run each acceptance command.
4. If a command fails, fix it and run it again, at most 2 times.
5. After 2 fix rounds, write the task to `BLOCKED.md` and go on.
6. Mark the task done only when every acceptance command exits 0.
7. When no task is open, run the gate and report each exit code.

## Team mode

Team mode runs only on request. The owner must say "team mode" or ask for the agents.

1. Run the workflow `workflows/deliver.js` with the Workflow tool.
2. The `orchestrator` hands each task card to the `designer`, the `worker` and the `collector`.
3. Code decides pass or fail from exit codes. Prose never decides.

## Role team

The role team runs only on request. The owner must say "role team". Never start it for a plain "deliver" request.

1. Ask the owner for the profile path. Copy `references/PROFILE.md` to the project plan folder if the project has no profile.
2. Run the workflow `workflows/team-build.js` with the Workflow tool. Pass `tasks` (the task file) and `profile` (the profile path). Both are required.
3. Pass `approvals` as `[{ "stop": "after the plan", "person": "<name>" }]` only when the owner names the person. Never invent a name.
4. The run ends with "waiting for owner: <stop>" at each of its 2 stops. Report that status and ask the owner.
5. Agents: `product-manager`, `engineering-manager`, `developer`, `document-author`, `qa`, `privacy-officer`. Each agent reads the profile first.
6. If the session does not load plugin workflows, give the script path `plugins/team-build/workflows/team-build.js` to the Workflow tool.

## Rules

- Ask the owner only for a failed push, a licence change or a red-line conflict.
- Keep each task card to 40 lines or less. Keep each agent answer to 30 lines or less.
- Push only when the owner sets `push: true` and a remote exists.
- Never add an attribution line to a commit.

## Comments in code

These rules apply in solo mode and to each agent that writes code.

- Do not add comments in code, in any language. Names, types, tests and docs explain the code. Docstrings, tool directives (`# type: ignore`, `// eslint-disable-next-line`), a shebang and licence headers stay.
- For each comment in the code that you touch, do one of these. Then delete the comment.
  1. If it names missing work of this task, do the work.
  2. If it explains why or how, move the text to a docstring, the README, an architecture decision record (ADR) or the folder `AGENTS.md`.
  3. If it names future work, add an entry to `TODO.md`: the file, a short task, and an owner or a ticket.
- If the project runs `python -m devkit_lints.lint_code`, that lint is the check for Python.
