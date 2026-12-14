---
description: "A reference of the iec-62304 skill: IEC 62304 software life cycle: rules."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# IEC 62304 software life cycle: rules

**Law or standard:** IEC 62304 medical device software, software life-cycle processes. The rows paraphrase the standard.

**Sources:** [IEC webstore: IEC 62304](https://webstore.iec.ch/)

Article numbers are a working baseline (checked 2026-12-08); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| IEC62304-01 | Each model of each chain has a fixed id tag | IEC 62304 5.3.3, 8.1.2 | a model id that ends in `latest`, or is empty |
| IEC62304-02 | A lock file pins the dependencies | IEC 62304 8.1.2 | `lock_file` unset, or the file is not in the repo |
| IEC62304-03 | Prompt files carry @vN | IEC 62304 8.1.1 | `prompts/extract.md` with no `@v1` in the name |
| IEC62304-04 | Safety class is declared | IEC 62304 4.3 | no safety class in the spec, or one that nobody set |
| IEC62304-05 | Anomalies in model output are tracked | IEC 62304 9 | wrong outputs that nobody logs or follows up |
