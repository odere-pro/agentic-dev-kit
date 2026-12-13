---
name: compliance-review
description: "Check a change against every regulation that its app declares. Use when asked if a change, prompt, model, output or data set breaks a declared regulation, and before a release or a merge that touches personal data, model calls, logs, audit or output text. Runs the code checks, loads the skill for each touched document, and reports one table. Never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*), Skill
---

# compliance-review: one pass over all declared documents

Bottom line: code finds violations, you read the rest, a person decides. Write "no violations found by these N checks", never "compliant".

## Steps

1. Run the review. It runs the router, every declared document and the drift check, and it prints the report:

```bash
uv run python -m devkit_regcheck review --app <app>
```

Without `uv`, replace `uv run python -m` with `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`.

2. Read the exit code. Exit 1 means a `FAIL`, a stale answer, or with `--strict` an open `REVIEW` row. Exit 2 means a check cannot run or the input is bad. The result is then not valid.
3. Fix each `fail:` line, or say why it is a false positive. A person answers each `warn:` line.
4. Find the documents that the change touches. Load the skill of each one and follow its steps. Use `reg-review` for the open `REVIEW` rows and the stale answers.
5. Run the review again. Show the report to a person.

## Report shape

```text
compliance-review on <app>
fail: <rule, file:line, fix>
warn: <rule, human question>
review open: <n>    stale: <n>
not declared but applies: <documents or none>
no violations found by these N checks
```

Each `FAIL` has one `fail:` line, or the report says `fail: none`. The last line agrees with the exit code:

- Exit 0: `no violations found by these N checks`.
- Exit 1 with a `FAIL`: `violations found: <n>`, followed by the other reasons.
- Exit 1 without a `FAIL`: `not passed: stale answers: <n>` or `not passed: open review rows under --strict: <n>`.
- Exit 2: `<n> checks could not run; the result is not valid`.

Not legal advice. Confirm with QA/RA and the DPO.
