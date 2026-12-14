---
description: "A reference of the iec-62366 skill: IEC 62366-1 usability: rules."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# IEC 62366-1 usability: rules

**Law or standard:** IEC 62366-1 application of usability engineering to medical devices. The rows paraphrase the standard.

**Sources:** [IEC webstore: IEC 62366-1](https://webstore.iec.ch/)

Article numbers are a working baseline (checked 2026-12-08); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| IEC62366-01 | Output schema has evidence and source fields | IEC 62366-1 5.5 | an output schema with no `evidence` or no `source` field |
| IEC62366-02 | No approved or compliant claim in app code | IEC 62366-1 5.5 | `LABEL = "Approved"` in app code |
| IEC62366-03 | Use scenarios are tested with users | IEC 62366-1 5.7, 5.9 | no record of users trying the output screen |
| IEC62366-04 | Known use errors are listed | IEC 62366-1 5.3 | no list of wrong uses, such as trust without a check |
