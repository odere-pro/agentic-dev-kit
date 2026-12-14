---
name: owasp-llm
description: "The OWASP Top 10 for LLM applications rules OWASP-01 to OWASP-06 for this repo. Use this skill first, before you read files or answer, when the user asks if a change or plan is fine, allowed, safe or a problem, or what must happen, and it touches model calls, tools or functions given to a model, output schemas, prompt files, injection test cases, or keys near prompts. Also use it before you finish such a change, and for any question about OWASP Top 10 for LLM applications. Cite its rule IDs in the answer. It reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# owasp-llm: OWASP Top 10 for LLM applications

**Applies when** an app lists `owasp-llm` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=owasp-llm APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg owasp-llm --app <app>    # or --app all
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
| OWASP-01 | No tools in a model call | critical | code |
| OWASP-02 | Output schema forbids extra fields | high | code |
| OWASP-03 | One eval case has the tag injection | high | code |
| OWASP-04 | No key-shaped string in a prompt file | critical | code |
| OWASP-05 | Model output is checked before it is used | medium | review |
| OWASP-06 | Input limits stop runaway use | low | review |

Code-checked: OWASP-01, OWASP-02, OWASP-03, OWASP-04. Review-only: OWASP-05, OWASP-06.

## Report shape

```text
owasp-llm on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

## Sample

```text
== <app>
PASS     OWASP-01  No tools in a model call
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
