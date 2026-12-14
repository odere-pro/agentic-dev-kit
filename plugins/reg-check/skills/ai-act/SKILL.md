---
name: ai-act
description: "The EU AI Act rules AIA-01 to AIA-06 for this repo. Use this skill first, before you read files or answer, when the user asks if a change or plan is fine, allowed, safe or a problem, or what must happen, and it touches AI output shown to people, labels on AI findings, human oversight, logging of AI use, eval sets and thresholds, model choice and heritage, or user-facing limits. Also use it before you finish such a change, and for any question about EU AI Act. Cite its rule IDs in the answer. It reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# ai-act: EU AI Act

**Applies when** an app lists `ai-act` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=ai-act APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg ai-act --app <app>    # or --app all
```

Without `uv`, replace `uv run python -m` with `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`.

## Steps

1. Run the command. Every `FAIL` is a critical or high violation that code found. Fix it, or say why it is a false positive. A `WARN` is a medium or low finding: answer its `human:` line.
2. Answer every `REVIEW` row from the files it names. Quote `file:line`. Write "unknown" when the files do not say.
3. To close a `REVIEW` row, run `uv run python -m devkit_regcheck answer --app <app> --rule <ID> --cite <file:line> --text "<answer>"`. It writes the row into the answers file (`[regcheck] answers`, default `<app>/docs/reg-review.md`). The row then shows `ANSWERED`. The `reg-review` skill gives the details.
4. For a change in this task, read [references/rules.md](references/rules.md). It shows what a violation looks like. Check the diff against each rule.
5. For a strict gate, add `--strict`. One open `REVIEW` row then gives exit 1.
6. Report in the shape below. End with the last `regcheck:` line of the command, which says "no violations found by these N checks". Never write the word "compliant" or "approved", also not in a disclaimer or a quote.

## Rules

| ID | Rule | Severity | Kind |
|---|---|---|---|
| AIA-01 | AI output is labelled as AI | high | code |
| AIA-02 | Human oversight: no automatic action | high | review |
| AIA-03 | Eval set and thresholds exist | high | code |
| AIA-04 | Use is logged | high | code |
| AIA-05 | Model heritage documented | high | code |
| AIA-06 | Limits stated for users (AI literacy) | medium | code |

Code-checked: AIA-01, AIA-03, AIA-04, AIA-05, AIA-06. Review-only: AIA-02.

## Tools

- `uv run python -m devkit_regcheck.ai_inventory` checks the AI inventory page: one row per model chain with its owner role, and every gateway call site. Add `--write` to refresh the page.

## Report shape

```text
ai-act on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

## Sample

```text
== <app>
PASS     AIA-01  AI output is labelled as AI
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
