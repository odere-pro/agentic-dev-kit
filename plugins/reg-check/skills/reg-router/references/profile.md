---
description: "A reference of the reg-router skill: the profile and its 11 closed fields."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# Regulation profile fields

Bottom line: the profile has 11 closed fields. Each field is `{value, evidence}`. Evidence is `file:line`. A field without evidence counts as `unknown`. Code checks that the cited file exists under the project root and has the cited line. If not, the router prints `evidence not found: <field> <file:line>` and the field counts as `unknown`.

| Field | Values | Question |
|---|---|---|
| domain | medical, general, unknown | Is the app for health or care? Only `medical` selects the medical documents. |
| personal_data | true, false, unknown | Does the app handle data about a person? |
| health_data | true, false, unknown | Does it handle data about health? |
| sweden | true, false, unknown | Is the app used in Sweden? |
| medical_purpose | true, false, unknown | Does the intended purpose name a diagnosis, test, urgency or treatment? |
| uses_model | true, false, unknown | Does the app call an AI model? |
| model_route | local_only, cloud_fallback, cloud_only, none, unknown | Where does the model run? |
| user_type | clinician, patient, staff, unknown | Who uses the output? |
| inside_ehr | true, false, unknown | Does the app run inside, or write to, an EHR? |
| essential_supplier | true, false, unknown | Does the app supply an essential service? |
| incident_signal | true, false, unknown | Does the app give an early signal of a cyber incident? |

## Example

```yaml
schema: regulation-profile
version: 1
app: <app>
fields:
  domain: {value: general, evidence: "README.md:1"}
  uses_model: {value: true, evidence: "models.yaml:1"}
  model_route: {value: cloud_fallback, evidence: "models.yaml:8"}
  inside_ehr: {value: unknown}
```

Other keys give exit 2, and the output names the key.
