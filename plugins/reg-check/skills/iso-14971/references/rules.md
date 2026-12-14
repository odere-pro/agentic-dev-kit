---
description: "A reference of the iso-14971 skill: ISO 14971 risk management: rules."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# ISO 14971 risk management: rules

**Law or standard:** ISO 14971:2019 application of risk management to medical devices. The rows paraphrase the standard.

**Sources:** [ISO 14971:2019](https://www.iso.org/standard/72704.html)

Article numbers are a working baseline (checked 2026-12-08); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| ISO14971-01 | Each hazard has a control and a test | ISO 14971 6.2 | a hazard row with no `control` or no `test`, or an empty `hazards` table |
| ISO14971-02 | Each named test exists | ISO 14971 6.2 | a hazard that names `test_x` when no test file defines `test_x` |
| ISO14971-03 | Residual risk is judged by a person | ISO 14971 6.3, 7 | a hazard with no recorded acceptance of the residual risk |
| ISO14971-04 | Hazard list is reviewed after a model change | ISO 14971 10 | a new model or prompt version that did not trigger a hazard review |
