---
name: mdr
description: "The MDR scope and device-software standards rules MDR-01 to MDR-05 for this repo. For the medical domain only: clinical, patient, health record or device software, or a profile with `domain: medical`. Not for other apps. Use this skill first, before you read files or answer, when the user asks if a change or plan is fine, allowed, safe or a problem, or what must happen, and it touches the intended purpose, prompts, output wording, UI text, any feature that could suggest a diagnosis, test, urgency or treatment, prompt or model versions, hazard lists, or alerts about faults in clinical data. Also use it before you finish such a change, and for any question about MDR scope and device-software standards. Cite its rule IDs in the answer. It reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# mdr: MDR scope and device-software standards

**Applies when** an app lists `mdr` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=mdr APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg mdr --app <app>    # or --app all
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
| MDR-01 | Intended purpose declared, medical_purpose false | critical | code |
| MDR-02 | No diagnosis, test or treatment advice in prompts or code | critical | code |
| MDR-03 | Prompts versioned (SOUP under configuration control) | high | code |
| MDR-04 | Vigilance hand-off described where faults in a device may show | high | review |
| MDR-05 | Hazard -> control -> test | high | review |

Code-checked: MDR-01, MDR-02, MDR-03. Review-only: MDR-04, MDR-05.

## Report shape

```text
mdr on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

## Sample

```text
== <app>
PASS     MDR-01  Intended purpose declared, medical_purpose false
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
