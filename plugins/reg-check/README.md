---
description: "The guide to the plugin reg-check: it checks code against the declared regulations."
tags: [readme, reg-check]
timestamp: 2026-12-08T00:26:40Z
---

# reg-check

One skill per regulation document, 12 in all, with a code checker. The checker reports PASS, FAIL, WARN or REVIEW per rule, with file and line. It never claims compliance.

## Use it

1. Find the regulations that apply to your app. Write this in Claude Code:

   ```text
   /reg-check:reg-router
   ```

2. Read the list of documents that Claude proposes, and confirm it. A person must do this step.
3. Before a merge or a release, check the app against each document on the list:

   ```text
   /reg-check:compliance-review
   ```

4. Fix each `fail:` line. It names the rule, the file and the line. A person answers each `warn:` line.
5. Answer the open questions of the report. Claude cites the line that proves each answer, and a person signs off:

   ```text
   /reg-check:reg-review
   ```

The report tells you what the checks found. It never says that your app is compliant.

## What it does

Claude loads the matching skill when a change touches personal data, prompts, logs, model calls, alerts or suppliers. The general documents are GDPR, the EU AI Act, NIS2 and the OWASP LLM list. The other 8 documents are for the medical domain only. The router selects them only when the regulation profile sets `domain: medical`. The checker reads `regulations.yaml` per app and reports each rule with file and line. It never claims compliance.

Some rules need app code that only one requirement builds, for example the audit writer. To tie such a rule to its requirement, add `built_by` to `regulations.yaml`:

```yaml
built_by: {PDL-01: REQ-10, AIA-04: REQ-10}
```

The rule is SKIP with `not built yet: REQ-10` until a test carries `req("REQ-10")`. Then the rule runs as usual. A requirement id that is not in the requirements file is a FAIL. Only rules that look for code that must exist accept `built_by`: PDL-01, AIA-01, AIA-04, EHDS-01 and NIS2-01. These rules read code tokens only, so a comment or a docstring does not satisfy them.

## Job skills and agent

| Name | Use |
|---|---|
| `reg-router` | Fills the regulation profile and runs `route` to pick the documents. |
| `compliance-review` | Runs `review`: the router, every declared document and the drift check in one report. |
| `reg-review` | Answers the open `REVIEW` rows with `file:line`, through the `answer` command. |
| `compliance-officer` | Agent. Reviews a diff and returns one report. It never edits a file. |

## Drift check

Run `uv run python -m devkit_regcheck drift --app <app>`. It reads the answers file. An answer is `STALE` when the file or line that it cites is gone. Add `#hash` to a citation to catch a changed line: `src/gate.py:42#1a2b3c4d`. The `answer` command adds the hash. Exit 1 means at least one answer is stale.

## Review report

Run `uv run python -m devkit_regcheck review --app <app>`. It runs the router, every declared document and the drift check, and it prints one report. Exit 0: no violation. Exit 1: a FAIL, a stale answer, or with `--strict` an open `REVIEW` row. Exit 2: a check cannot run, or the input is bad.

## Answer command

Run `uv run python -m devkit_regcheck answer --app <app> --rule <ID> --cite <file:line> --text "<answer>"`. It checks the rule, the cited file and line, and the text length (20 characters or more). Then it writes or replaces the row of the rule in the answers file, with a pinned hash. It never writes the sign-off cell: a person does. Exit 2 means bad input, and the output names the reason.

## Evidence check

The router checks each evidence value of the regulation profile. If the cited file is missing or has fewer lines than the cited line, the router prints `evidence not found: <field> <file:line>` and treats the field as `unknown`.

## Model chains

Each role in the models file lists chains: `roles.<role>.chains."<n>": {models: [<ref>, ...]}`. A chain has one or more models. The rules check every model and route of every chain. They check the allowed host, a fixed model id, and zero retention with no data collection on cloud routes. A run-1 `pairs:` entry reads as a chain of two models.

## AI inventory

Run `uv run python -m devkit_regcheck.ai_inventory`. It checks the inventory page (`[regcheck] ai_inventory`) against the models file and the code. The page has one row per chain with its owner role, weights and data class. Add `--write` to refresh the page. Exit 1 means a finding. Exit 2 means a bad models file.

## Exit codes

Exit 0: no violation. Exit 1: a rule failed. Exit 2: a check cannot run, such as an import failure in the loader (status `ERROR`).

## Needs

`pii-guard`. The checker runs with `python3` 3.11 or later and the standard library only. It needs no package install.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install reg-check@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
