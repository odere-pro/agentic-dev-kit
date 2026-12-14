---
name: reg-router
description: "Select which regulation documents apply to an app. Use this skill first, before you read files or answer, when the user asks which regulations, laws or standards apply to an app or a feature. Also use it when a new app starts, before the first regulation check of an app, and when the app gets a new model route, a new market or a new domain. Fills the regulation profile with evidence, runs the router, and proposes the regulations file. A person confirms."
allowed-tools: Read, Grep, Glob, Write, Bash(uv run python -m devkit_regcheck*), Bash(PYTHONPATH=* python3 -m devkit_regcheck*)
---

# reg-router: which documents apply

Code decides. This skill fills the profile with proof, then runs the router. Never choose a document by judgment.

## Steps

1. Open the profile (`[regcheck] profile`, default `<app>/spec/regulation-profile.yaml`). If it is missing, create it from [references/profile.md](references/profile.md).
2. Set `domain` first: `medical` for a health or care app, else `general`. Fill each field from the spec, the models file and the code. Write `{value, evidence}` and give `file:line` as evidence. Quote the line you read.
3. Leave a field as `unknown` when no file proves it. Never guess. `unknown` selects the document. Code checks each evidence value. If the file is missing or has fewer lines than the cited line, the router prints `evidence not found: <field> <file:line>`. It then treats the field as `unknown`.
4. Run the router:

```bash
uv run python -m devkit_regcheck route --app <app>    # or add --profile <file>
```

Without `uv`, replace `uv run python -m` with `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m`.

5. Read the table. Exit 1 means an `applies` document is not declared. Exit 2 means the profile is invalid; the output names the field.
6. Show the proposed `regulations.yaml` to a person. The router never removes a declared document. A person confirms each change.
7. For each document that applies, load its skill and run the check command that the skill gives.

## Marks

| Mark | Meaning |
|---|---|
| applies | Run the document skill. Declare the document. |
| limited | Run the skill. Some rules carry less weight. |
| not now | The facts do not select it today. |
| if scope changes | Check again when the named field changes. |

## Documents

| Document | Title | Fields read |
|---|---|---|
| gdpr | GDPR | personal_data, health_data |
| gdpr Art 28, 44 | GDPR processor and transfer rules | model_route |
| pdl | Swedish patient data rules | domain, sweden, health_data |
| mdr | MDR scope and device-software standards | domain, medical_purpose |
| ai-act | EU AI Act | uses_model |
| ehds | European Health Data Space | domain, inside_ehr, medical_purpose |
| nis2 | NIS2 / Swedish Cybersecurity Act | essential_supplier, incident_signal |
| hslf-fs | HSLF-FS 2016:40 audit and access log rules | domain, sweden, health_data |
| osl | Swedish secrecy law (OSL) | domain, sweden, health_data, inside_ehr |
| iec-62304 | IEC 62304 software life cycle | domain, medical_purpose |
| iso-14971 | ISO 14971 risk management | domain, medical_purpose |
| iec-62366 | IEC 62366-1 usability | domain, medical_purpose, user_type |
| owasp-llm | OWASP Top 10 for LLM applications | uses_model |

An `unknown` value in a field that a row reads gives `applies`. A row that reads `domain` is a domain document: it applies only when `domain` has that value with evidence. Any other value, `unknown` included, gives `if scope changes`.

## Report shape

```text
route on <app>: applies n, limited n, not now n, if scope changes n
missing: <documents that apply and are not declared>
unknown: <fields without evidence>
```

Not legal advice. Confirm with QA/RA and the DPO. Never write the word "compliant" or "approved", also not in a disclaimer or a quote.
