---
name: team-run
description: "Works a task file such as TASKS.md until no task is open, and finds a change of the code or the tasks since the last run. Use this skill first, before you read the task file or start a task, when the user asks to deliver, build out, finish, continue or resume the tasks in a task file, or to run the role team or team mode. Solo mode is the default: one session, tasks in order, then the gate. Team mode and the role team run only on request, and this skill starts their workflows with the right arguments."
allowed-tools: Read, Glob, Grep, Write, Edit, Bash
---

# team-run

Bottom line: run the tasks alone, in order, then run the gate. Use the team only when the owner asks for it.

## Solo mode (default)

1. Read `TASKS.md`. Pick the first open task.
2. Before each task, look for a change since the last check: `git rev-parse HEAD`, `git status --porcelain` and the text of `TASKS.md`.
3. If one changed, read the diff. Update the open tasks, add an entry to `PLAN-CHANGES.md` with the next plan version, then go on. Ask the owner only for a large change. A large change cuts a task, changes the acceptance criteria (AC) of a done task, or touches a red line.
4. Read the design card of the task. Write the tests first and see them fail.
5. Build the task. Run each acceptance command.
6. If a command fails, fix it and run it again, at most 2 times.
7. After 2 fix rounds, write the task to `BLOCKED.md` and go on.
8. Mark the task done only when every acceptance command exits 0.
9. When no task is open, run the gate and report each exit code.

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
4. The run ends with "waiting for owner: <stop>" at each of its stops. Report that status and ask the owner. The stops are "after the plan", "before the close" and "after a replan".
5. The run looks for a change at its start and before each build round. A change is an edit of the task file, a product or design source of the profile, or code that the team did not write. Then it pauses, the product manager (PM) and the engineering manager (EM) replan the affected tasks, and the plan version goes up. `PLAN-CHANGES.md` next to the task file holds one entry for each version. Each agent prompt names the version.
6. A large replan ends with "waiting for owner: after a replan". To go on, run again with `resumed: true` and the approval `{ "stop": "after a replan", "person": "<name>" }`. One approval passes one replan stop.
7. These tasks go to `BLOCKED.md` next to the task file. The run never builds them again.
   - A task that fails QA after 2 send-backs.
   - A task in lane `qa` that fails 3 checks.
   - A task whose agent returns no result.

   A task that waits on a blocked task ends the run with "blocked on owner". Report each blocked task to the owner.
8. Pass `budget` only when the owner asks for a limit. Use `low` for 10 tasks or less, `medium` for 25 or less, and `large` for 40 or less. The run can end with "budget spent", "waiting for owner: replan limit N" or "waiting for owner: code keeps changing". Report the status and the `units_spent` value, then ask the owner.
9. Agents: `product-manager`, `engineering-manager`, `developer`, `document-author`, `qa`, `privacy-officer`. Each agent reads the profile first.
10. If the session does not load plugin workflows, give the script path `plugins/team-build/workflows/team-build.js` to the Workflow tool.

## Rules

- Ask the owner only for a failed push, a licence change, a red-line conflict or a large replan.
- Keep each task card to 40 lines or less. Keep each agent answer to 30 lines or less.
- Push only when the owner sets `push: true` and a remote exists.
- Never add an attribution line to a commit.

## Comments in code

These rules apply in solo mode and to each agent that writes code.

- Do not add comments or docstrings in code, in any language. A docstring is a comment. Names, types and tests explain the code.
- These stay: tool directives (`# type: ignore`, `# noqa`, `// eslint-disable-next-line`, `//go:build`), a shebang on line 1, encoding lines and licence headers.
- For each comment or docstring in the code that you touch, do one of these. Then delete the comment.
  1. If it names missing work of this task, do the work.
  2. If it explains why or how, move the text to the folder `AGENTS.md` or to an architecture decision record (ADR).
  3. If it names future work, add an item to the folder `TODO.md`: the item, why it is open, and an owner or a ticket.
- A framework can read text at runtime, for example a Model Context Protocol (MCP) tool description, an API endpoint description or CLI help. Put that text in an explicit `description=` argument, not in a docstring.
- If the project runs `python -m devkit_lints.lint_code`, that lint is the check for Python.
- A new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change. A fact or an open item goes there, not into code. If the project runs `python -m devkit_lints.lint_structure`, that lint is the check.
