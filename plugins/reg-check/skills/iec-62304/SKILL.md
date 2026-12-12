---
name: iec-62304
description: "Check this repo for violations of IEC 62304 software life cycle. For the medical domain only: use it when the app is a medical app or the profile sets `domain: medical`; skip it for other apps. Use automatically before finishing any change to model ids, model chains, dependency or lock files, prompt file names and versions, or software safety class; also when asked whether a change is allowed under IEC 62304 software life cycle. Reports PASS, FAIL, WARN or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m devkit_regcheck*)
---

# iec-62304: IEC 62304 software life cycle

**Applies when** an app lists `iec-62304` in its regulations file (`[regcheck] regulations` in `devkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=iec-62304 APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m devkit_regcheck --reg iec-62304 --app <app>    # or --app all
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
| IEC62304-01 | Each model of each chain has a fixed id tag | high | code |
| IEC62304-02 | A lock file pins the dependencies | high | code |
| IEC62304-03 | Prompt files carry @vN | high | code |
| IEC62304-04 | Safety class is declared | medium | review |
| IEC62304-05 | Anomalies in model output are tracked | low | review |

Code-checked: IEC62304-01, IEC62304-02, IEC62304-03. Review-only: IEC62304-04, IEC62304-05.

## Report shape

```text
iec-62304 on <app>: FAIL n, WARN n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <severity> <what> (<file:line>)  -> fix: <one line>
WARN   <ID> <severity> <what> (<file:line>)  -> human: <answer>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     IEC62304-01  Each model of each chain has a fixed id tag
regcheck: PASS n, REVIEW n; no violations found by these n checks.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
