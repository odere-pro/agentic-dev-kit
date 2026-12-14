---
name: osl
description: "The Swedish secrecy law (OSL) rules OSL-01 to OSL-03 for this repo. For the medical domain only: clinical, patient, health record or device software, or a profile with `domain: medical`. Not for other apps. Use this skill first, before you read files or answer, when the user asks if a change or plan is fine, allowed, safe or a problem, or what must happen, and it touches traces, error and exception messages, or logs that could carry record or note text, or suppliers that see record text. Also use it before you finish such a change, and for any question about Swedish secrecy law (OSL). Cite its rule IDs in the answer. It reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# osl: Swedish secrecy law (OSL)

**Applies when** an app lists `osl` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=osl APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg osl --app <app>    # or --app all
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
| OSL-01 | Traces hold no content | critical | code |
| OSL-02 | No variable in the message of a raise | high | code |
| OSL-03 | Secrecy holds across suppliers | medium | review |

Code-checked: OSL-01, OSL-02. Review-only: OSL-03.

## Report shape

```text
osl on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

## Sample

```text
== <app>
PASS     OSL-01  Traces hold no content
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
