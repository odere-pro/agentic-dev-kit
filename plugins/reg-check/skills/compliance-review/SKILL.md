---
name: compliance-review
description: "Check a change against every regulation that its app declares. Use when asked if a change, prompt, model, output or data set breaks a declared regulation, and before a release or a merge that touches personal data, model calls, logs, audit or output text. Runs the code checks, loads the skill for each touched document, and reports one table. Never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*), Skill
---

# compliance-review: one pass over all declared documents

Bottom line: code finds violations, you read the rest, a person decides. Write "no violations found by these N checks", never "compliant".

## Steps

1. Run the router to see which documents apply:

```bash
uv run python -m devkit_regcheck route --app <app>
```

2. Run every declared document:

```bash
uv run python -m devkit_regcheck --reg all --app <app>
```

3. List each `FAIL` with its `why:` and `fix:` lines. Fix it, or say why it is a false positive.
4. List each `WARN` with its `human:` line. A person answers it.
5. Find the documents that the change touches. Load the skill of each one and follow its steps. Use `reg-review` for the open `REVIEW` rows.
6. Run `uv run python -m devkit_regcheck drift --app <app>`. Report each `STALE` answer. A stale answer counts as open.
7. Report in the shape below.

## Report shape

```text
compliance-review on <app>
fail: <rule, file:line, fix>
warn: <rule, human question>
review open: <n>    stale: <n>
not declared but applies: <documents>
no violations found by these N checks
```

Not legal advice. Confirm with QA/RA and the DPO.
