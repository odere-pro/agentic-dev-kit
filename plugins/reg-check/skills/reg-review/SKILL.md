---
name: reg-review
description: "Answer the open review rows of a regulation check from the files they name. Use when regcheck shows REVIEW or WARN rows, when an answer is STALE, or when asked to close the review rules of an app. Writes each answer with file:line into the answers file and runs the drift check. A person signs off."
allowed-tools: Read, Grep, Glob, Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# reg-review: answer the review rows

Bottom line: each answer cites the line that proves it. A person signs off. Write "unknown" when the files do not say.

## Steps

1. List the open rows:

```bash
uv run python -m devkit_regcheck --reg all --app <app>
```

Without `uv`, replace `uv run python -m` with `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`.

2. For each `REVIEW` row, read the files that its question names. Do not read other files.
3. Write the answer with the `answer` command. Give the rule ID, the cited `file:line` and the text:

```bash
uv run python -m devkit_regcheck answer --app <app> --rule <ID> --cite <file:line> --text "<answer>"
```

4. The command pins the cited line with a hash, and it writes the row into the answers file (`[regcheck] answers`, default `<app>/docs/reg-review.md`). It never writes the sign-off cell.
5. Use 20 characters or more per answer. Do not use the `|` character. Exit 2 means the command wrote nothing, and the output gives the reason.
6. Run the drift check:

```bash
uv run python -m devkit_regcheck drift --app <app>
```

7. Redo each `STALE` answer from the current file. Exit 1 means at least one answer is stale.
8. Show the new rows to a person. The person confirms each one and fills the sign-off cell.

Never write "compliant" or "approved". Not legal advice. Confirm with QA/RA and the DPO.
