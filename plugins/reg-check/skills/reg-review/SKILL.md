---
name: reg-review
description: "Answer the open review rows of a regulation check from the files they name. Use when regcheck shows REVIEW or WARN rows, when an answer is STALE, or when asked to close the review rules of an app. Writes each answer with file:line into the answers file and runs the drift check. A person signs off."
allowed-tools: Read, Grep, Glob, Edit, Bash(uv run python -m devkit_regcheck*)
---

# reg-review: answer the review rows

Bottom line: each answer cites the line that proves it. A person signs off. Write "unknown" when the files do not say.

## Steps

1. List the open rows:

```bash
uv run python -m devkit_regcheck --reg all --app <app>
```

2. For each `REVIEW` row, read the files that its question names. Do not read other files.
3. Write one row per rule in the answers file (`[regcheck] answers`, default `<app>/docs/reg-review.md`):

```text
| GDPR-07 | A person confirms each finding in src/ui/confirm.py:42 before export. | name, date |
```

4. Cite `file:line`. Add `#hash` to pin the line. Get the hash with `python -c "from devkit_regcheck.drift import line_hash; print(line_hash('<line text>'))"`.
5. Use 20 characters or more per answer. A shorter answer stays `REVIEW`.
6. Run the drift check:

```bash
uv run python -m devkit_regcheck drift --app <app>
```

7. Redo each `STALE` answer from the current file. Exit 1 means at least one answer is stale.
8. Show the new rows to a person. The person confirms each one.

Never write "compliant" or "approved". Not legal advice. Confirm with QA/RA and the DPO.
