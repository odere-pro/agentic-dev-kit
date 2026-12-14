---
description: "A reference of the hslf-fs skill: HSLF-FS 2016:40 audit and access log rules: rules."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# HSLF-FS 2016:40 audit and access log rules: rules

**Law or standard:** Socialstyrelsen regulation HSLF-FS 2016:40 on record keeping and personal data in health care.

**Sources:** [HSLF-FS 2016:40, Socialstyrelsen](https://www.socialstyrelsen.se/kunskapsstod-och-regler/regler-och-riktlinjer/foreskrifter-och-allmanna-rad/)

Article numbers are a working baseline (checked 2026-12-08); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| HSLF-01 | Audit code writes each configured audit field | HSLF-FS 2016:40 4 kap | a name in `audit_fields` that the audit event never writes |
| HSLF-02 | The audit call sits in a finally block | HSLF-FS 2016:40 4 kap | an `AuditWriter(...)` call after the read, outside `finally`, so a failed read leaves no line |
| HSLF-03 | Audit fields include the model that answered | HSLF-FS 2016:40 4 kap, AI output as record input | `audit_fields` with no `model_id` field |
| HSLF-04 | Log follow-up has an owner and a rhythm | HSLF-FS 2016:40 4 kap | no named person or interval for reading the audit log |
| HSLF-05 | Audit lines are kept for the stated period | HSLF-FS 2016:40 4 kap | no stated keep period, or a period that nobody set |
