---
description: "Record of the evals of storybook-kit: the cases, the results with and without the skills, the cost and the limits."
tags: [eval, storybook-kit, docs]
timestamp: 2026-12-22T14:00:00Z
---

# Evals of storybook-kit

Bottom line: each skill started on its request and stayed quiet on a near one. In a real Storybook, the skills gave a better result in 3 of 7 tasks and an equal result in 4. In one of these 4, an extra story had a fault. One run for each case is a small sample.

## Triggers

Model: `claude-sonnet-5-5`, 1 run for each case, on 2026-12-22.

| Cases | Passed |
|---|---|
| A plain request, such as "Why is my canvas blank?" | 7 of 7 |
| A different subject | 7 of 7 |
| A near subject, such as a blank HTML canvas element or a user story | 7 of 7 |

The near subjects replaced the different subjects in the cases of this folder.

## Behaviour, with and without the skills

The model and the date are the same. The case files say 3 runs, as in the other plugins of the kit. These results come from 1 run with `--runs 1`.

The runner gives a score. It is not a fair comparison, because the run without the skills cannot run `devkit_storybook.facts`, and one check asks for it. Some file checks also accept one solution only. So the files of 12 runs went into a real Storybook 11.0.8 with the story tests and the static build. The 2 audit runs changed no file.

| Task | Score with | Score without | Result in a real Storybook |
|---|---|---|---|
| Close the open Guide items | 1.00 | 0.88 | Equal. Both work |
| Write the stories of a button | 1.00 | 0.67 | Better with the skills. Both pass the tests, but the run without them missed the 2 project rules in `AGENTS.md` |
| Add a screenshot test | 0.83 | 0.33 | Better with the skills. The image is made, the second run passes, and a visible change fails. Without them, Vitest stops at the start and no test runs |
| Find a planted fault | 1.00 | 0.60 | Equal. Both found the decorator and corrected it |
| Audit with 4 planted faults | 1.00 | 0.80 | Equal. Both found all 4 |
| Correct the configuration for version 11 | 1.00 | 0.00 | Better with the skills. The run without them changed nothing and said that it did not know version 11 |
| Write a local addon | 0.86 | 0.29 | Equal for the panel: both work. Worse with the skills in one part: that run also added a story that shows the wrong text |

## What the runs changed

- The run with the skills lost a point 2 times on correct code. The 2 checks are now wider: `screenshot-assertion` and `empty-text`.
- 6 of the 9 runs with the skills gave the project path without `--root` and got an error. `facts` and `audit` now accept both forms.
- The wrong text in the addon story came from a parameter with the value `undefined`. This fact is now in the references, with 2 facts about screenshot tests.

These corrections came after the runs. The behaviour cases did not run again. After the runs, the audit also got the rule `QA-14`, and the skills got small corrections from the review.

## Agents of team-build

One `worker` and one `developer` got a task that named no skill. Each one started as a subagent with `team-build` and `storybook-kit`.

| Agent | Task | Skill that it loaded |
|---|---|---|
| `worker` | A task card: add a story for a button | `storybook-kit:storybook-stories` |
| `developer` | The canvas of a component gallery is blank | `storybook-kit:storybook-debug` |

## Cost

| Run | USD |
|---|---|
| 14 trigger cases | 0.71 |
| 7 behaviour cases, with and without | 1.47 |
| 7 near cases | 0.24 |
| 2 agent runs | 0.50 |
| Total | 2.92 |

## Run them again

```bash
copy=$(uv run python -m devkit_lints.eval_copy plugins/storybook-kit out/eval-plugins/storybook-kit)
claude plugin eval "$copy" --runs 1 --scaffold --trust-plugin --no-publish --allow-tools Bash Edit Write --max-cost-usd 5
```
