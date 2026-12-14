---
name: gdpr
description: "The GDPR rules GDPR-01 to GDPR-12 for this repo. Use this skill first, before you read files or answer, when the user asks if a change or plan is fine, allowed, safe or a problem, or what must happen, and it touches code, data, prompts, logs, traces, config or specs that touch personal or special category data, a model call, an endpoint, a log line, synthetic data, or a release with real data. Also use it before you finish such a change, and for any question about GDPR. Cite its rule IDs in the answer. It reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# gdpr: GDPR

**Applies when** an app lists `gdpr` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=gdpr APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg gdpr --app <app>    # or --app all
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
| GDPR-01 | Regulations declared, each with a skill and requirements | high | code |
| GDPR-02 | No PII outside synthetic data | critical | code |
| GDPR-03 | Gateway refuses unmasked PII | critical | code |
| GDPR-04 | Traces hold no content | critical | code |
| GDPR-05 | Audit lines are content-free | high | code |
| GDPR-06 | Endpoints on the allowlist; OpenRouter zdr + no data collection | high | code |
| GDPR-07 | No free text in log calls | high | code |
| GDPR-08 | Human decides | critical | review |
| GDPR-09 | DPIA before real data | high | review |
| GDPR-10 | Every model call goes through the gateway | critical | code |
| GDPR-11 | Each cloud route of a chain is zero-retention and denies data collection | critical | code |
| GDPR-12 | Each route of a chain is on the allowed hosts | high | code |

Code-checked: GDPR-01, GDPR-02, GDPR-03, GDPR-04, GDPR-05, GDPR-06, GDPR-07, GDPR-10, GDPR-11, GDPR-12. Review-only: GDPR-08, GDPR-09.

## Report shape

```text
gdpr on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

## Sample

```text
== <app>
PASS     GDPR-01  Regulations declared, each with a skill and requirements
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
