---
name: slice-plan
description: "Split one requirement or one feature into small slices before any code. Writes only the slice plan file (default out/slice-plan.md). Use when asked to plan, split or slice a feature, or when a requirement ID such as AB-M3 looks too big for one change."
allowed-tools: Read, Glob, Grep, Write(out/slice-plan.md), Bash(make slice-check*), Bash(uv run python -m devkit_lints.slice_check*), Bash(PYTHONPATH=* python3 -m devkit_lints.slice_check*)
---

# slice-plan

Input: one requirement ID or one feature text. Output: the plan file. This skill changes no other file. It writes no code, no test and no doc.

## Steps

1. Run `make slice-check ARGS=--budget`. Without `make`, run `uv run python -m devkit_lints.slice_check --budget`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.slice_check --budget`. It prints `lines`, `ids`, `plan` and the source of the budget. Never write the budget numbers from memory.
2. For an ID, find it in the spec files of the app and read its text. For a feature text, read the text only.
3. Find the files that the work touches with Glob and Grep. Read the folder `AGENTS.md` of each app folder you plan to touch. Read at most 10 files in all. A plan needs paths and behaviors, not a full read of the code.
4. Cut the work into slices. Each slice delivers one behavior that a test can show. Order the slices so that each one builds on the slices before it.
5. Estimate the production lines of each slice. Tests, docs, lock files and data files do not count. If a slice is over the `lines` budget, split it again.
6. If the work is small and fits the budget, write 1 slice. Do not split a small fix to look thorough.
7. Write the plan file with the Write tool, in the shape below. The path is the `plan` value of step 1. Never use Edit.
8. Run the same command with `--plan <plan path>` instead of `--budget`. Exit 0 means that the plan is valid.
9. If the command prints findings, fix each one in the text. Write the file one more time. Check it again. Never write a third time.
10. Stop. Reply with the number of slices, the path and the full plan text, the same text as in the file. Name each finding that is left. Do not start slice 1.

## Output shape

Start with one line: the budget that step 1 printed, and its source `devkit.toml [slice]`. The line names the `lines` number. Then one section per slice, numbered from 1. Each section has these 5 fields, in this order, with these exact labels:

```text
## Slice 1: <short name>

- Goal: <one sentence>
- Files: <paths, one or more>
- First test: <the test to write first, with the behavior it shows>
- Line estimate: <number> production lines
- Explain: <what the author must be able to explain: why this approach, what breaks if one line changes, which test fails for which fault>
```

## Rules

- Each slice holds one requirement ID at most (`ids` in `[slice]`).
- Each line estimate is a number. It is not over the `lines` budget.
- A slice with a field missing is not a slice. Fill all 5 fields or merge the slice.
- If one slice must pass the budget, write the line `slice-override: slice <N> <reason>`. Use this only when the owner agrees.
- Use paths, IDs and counts. Never write a data value or fixture value.
- The size check of the change (`make slice-check REPORT=1`) runs after code exists. This skill runs before code, so it does not run it.
