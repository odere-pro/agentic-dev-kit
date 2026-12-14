---
name: team-run
description: "Works a task file such as TASKS.md until no task is open, and finds a change of the code or the tasks since the last run. Use this skill first, before you read the task file or start a task, when the user asks to deliver, build out, finish, continue or resume the tasks in a task file, or to run the role team or team mode. A plain deliver request runs with devkit in the default mode. The default is team mode: the delivery team works the tasks. The setting [team] mode in devkit.toml can opt out to solo mode or opt in to the role team, and the words of the owner override the setting. This skill starts the team workflows with the right arguments."
allowed-tools: Read, Glob, Grep, Write, Edit, Bash(uv run python -m devkit_tasks*), Bash(PYTHONPATH=* python3 -m devkit_tasks*), Bash(make *), Bash(git status*), Bash(git diff*), Bash(git log*)
---

# team-run

Bottom line: a deliver request runs with devkit. The delivery team works the tasks, unless the owner or `devkit.toml` picks solo mode or the role team.

## Pick the mode

Do this first for each deliver request.

1. If the owner says "solo", "alone" or "in this session", use solo mode. If the owner says "team mode" or asks for the agents, use team mode. If the owner says "role team", use the role team.
2. If not, run `uv run python -m devkit_tasks mode`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_tasks mode`. It prints `mode: solo`, `mode: team` or `mode: role`. Use that mode. The value comes from the key `mode` in the `[team]` table of `devkit.toml`. Without the key, the mode is `team`.
3. If the command exits 2, the setting is bad. Report the message to the owner and use team mode.

## Solo mode

Solo mode runs when the owner asks for it or when `devkit_tasks mode` prints `mode: solo`.

Code keeps the state of solo mode. Run each command as `uv run python -m devkit_tasks <command>`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_tasks <command>`. The default task file is `TASKS.md`. Add `--tasks <path>` for another file.

The acceptance commands of a task are the code spans of its `acceptance commands` cell, with `;` between them. A part of the cell that is not one code span is prose, and it is not a command. Each command stops after 600 seconds. Add `--timeout <seconds>` to change this limit. A command that stops gets exit code 124.

No shell runs a command. A command is one program with its arguments, and `&&` or `;` can join commands. A pipe, a redirect or `$(...)` makes `check` exit 2.

1. Run `changed` to look for a change since the last check. It compares the commit, the dirty files and the task file with the saved print. `done` saves the print, so the edits of your own task are not a change.
2. If it prints `state: no saved print`, run `changed --save` and go to step 3.
3. If it prints `changed: yes`, read the diff. Update the open tasks, add an entry to `PLAN-CHANGES.md` with the next plan version, then run `changed --save`. Ask the owner only for a large change. A large change cuts a task, changes the acceptance criteria (AC) of a done task, or touches a red line.
4. Run `next`. It prints the id, the title and the acceptance commands of the first open task that is not in `BLOCKED.md`. If it prints `no task is open` and exits 3, go to step 10.
5. Read the design card of the task. Write the tests first and see them fail.
6. Build the task.
7. Run `check <id>`. It runs each acceptance command and prints `PASS` or `FAIL`. Under a failed command, it shows the last 5 lines of the output of that command.
8. On `FAIL`, fix the cause and run `check <id>` again. The command prints `round <n> of 2`. A pass sets the count to 0.
9. When `check` prints `round 2 of 2, block the task`, run `block <id> --reason "<why>"`. It writes the task to `BLOCKED.md` and `next` never returns it. On `PASS`, run `done <id>`. It marks the task done and refuses unless the last check passed. Go to step 1.
10. Run the gate and report each exit code.

## Team mode (default)

Team mode runs when `devkit_tasks mode` prints `mode: team`, or when the owner says "team mode" or asks for the agents.

1. Run the workflow `workflows/deliver.js` with the Workflow tool. Pass `pluginRoot` with the value `${CLAUDE_PLUGIN_ROOT}`. When the project has no `devkit_context` on its Python path, also pass `contextRoot` with the folder of the plugin `house-rules`. Then each agent runs the context commands from that folder.
2. The `orchestrator` hands each task card to the `designer`, the `worker` and the `collector`. The `designer` fills the `reads` list of the card from `devkit_context for`, and the `worker` reads that list first.
3. Code decides pass or fail from exit codes. Prose never decides.

## Role team

The role team runs only on request or when `devkit_tasks mode` prints `mode: role`. To ask for it, the owner says "role team". Never start it for a plain "deliver" request when the mode is `solo` or `team`.

1. Ask the owner for the profile path. Copy `references/PROFILE.md` to the project plan folder if the project has no profile.
2. Run the workflow `workflows/team-build.js` with the Workflow tool. Pass `tasks` (the task file) and `profile` (the profile path). Both are required. Also pass `pluginRoot` with the value `${CLAUDE_PLUGIN_ROOT}`, so that each agent runs the task commands from this plugin. When the project has no `devkit_context` on its Python path, also pass `contextRoot` with the folder of the plugin `house-rules`. Then each agent runs the context commands from that folder.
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
9. Agents: `product-manager`, `engineering-manager`, `developer`, `document-author`, `qa`, `privacy-officer`. Each agent reads the profile first. The `engineering-manager` fills the `reads` list of each task from `devkit_context for`. Each answer gives `pack_reads`, `extra_reads` and `stale_cited`, and the run returns `needed_read_share` in its numbers.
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
- If the plugin `house-rules` is installed and the project runs `python -m devkit_lints.lint_code`, that lint is the check for Python.
- A new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change. A fact or an open item goes there, not into code. If the plugin `house-rules` is installed and the project runs `python -m devkit_lints.lint_structure`, that lint is the check.
