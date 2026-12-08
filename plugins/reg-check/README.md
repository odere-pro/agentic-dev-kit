# reg-check

One skill per regulation: GDPR, Swedish patient data, MDR, AI Act, EHDS, NIS2. A code checker reports PASS, FAIL or REVIEW per rule, with file and line.

## What it does

Claude loads the matching skill when a change touches personal data, prompts, logs, intended purpose, FHIR, alerts or suppliers. The checker reads `regulations.yaml` per app and reports each rule with file and line. It never claims compliance.

Some rules need app code that only one requirement builds, for example the audit writer. To tie such a rule to its requirement, add `built_by` to `regulations.yaml`:

```yaml
built_by: {PDL-01: REQ-10, AIA-04: REQ-10}
```

The rule is SKIP with `not built yet: REQ-10` until a test carries `req("REQ-10")`. Then the rule runs as usual. A requirement id that is not in the requirements file is a FAIL. Only rules that look for code that must exist accept `built_by`: PDL-01, AIA-01, AIA-04, EHDS-01 and NIS2-01. These rules read code tokens only, so a comment or a docstring does not satisfy them.

## Needs

`pii-guard`, and the `agentic-dev-kit` Python package for the checker.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install reg-check@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
