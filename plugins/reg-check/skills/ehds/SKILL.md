---
name: ehds
description: "Check this repo for violations of European Health Data Space. For the medical domain only: use it when the app is a medical app or the profile sets `domain: medical`; skip it for other apps. Use automatically before finishing any change to FHIR reading or writing, EHR integration, EHR logging, or who can access record data through the feature; also when asked whether a change is allowed under European Health Data Space. Reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*)
---

# ehds: European Health Data Space

**Applies when** an app lists `ehds` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=ehds APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg ehds --app <app>    # or --app all
```

## Steps

1. Run the command. Every `FAIL` is a critical or high violation that code found. Fix it, or say why it is a false positive. A `WARN` is a medium or low finding: answer its `human:` line.
2. Answer every `REVIEW` row from the files it names. Quote `file:line`. Write "unknown" when the files do not say.
3. To close a `REVIEW` row, write the answer in the answers file (`[regcheck] answers`, default `<app>/docs/reg-review.md`) as `| ID | answer with file:line |`. The row then shows `ANSWERED`.
4. For a change in this task, read [references/rules.md](references/rules.md). It shows what a violation looks like. Check the diff against each rule.
5. For a strict gate, add `--strict`. One open `REVIEW` row then gives exit 1.
6. Report in the shape below. Never write "compliant" or "approved". Write "no violations found by these N checks".

## Rules

| ID | Rule | Severity | Kind |
|---|---|---|---|
| EHDS-01 | FHIR in via standard models | high | code |
| EHDS-02 | Does not bypass the EHR logging component | high | review |
| EHDS-03 | Does not widen access | high | review |

Code-checked: EHDS-01. Review-only: EHDS-02, EHDS-03.

## Report shape

```text
ehds on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     EHDS-01  FHIR in via standard models
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
