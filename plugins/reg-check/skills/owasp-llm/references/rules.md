---
description: "A reference of the owasp-llm skill: OWASP Top 10 for LLM applications: rules."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# OWASP Top 10 for LLM applications: rules

**Law or standard:** OWASP Top 10 for LLM Applications 2025.

**Sources:** [OWASP GenAI Security Project: LLM Top 10](https://genai.owasp.org/llm-top-10/)

Source text: OWASP Top 10 for LLM Applications 2025, OWASP Foundation, licensed CC BY-SA 4.0. The rows are our own short summary.

Article numbers are a working baseline (checked 2026-12-08); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| OWASP-01 | No tools in a model call | OWASP LLM06 Excessive Agency | `tools=`, `functions=` or `tool_choice=` in a call |
| OWASP-02 | Output schema forbids extra fields | OWASP LLM05 Improper Output Handling | an output schema without `extra="forbid"` |
| OWASP-03 | One eval case has the tag injection | OWASP LLM01 Prompt Injection | an eval set with no case tagged `injection` |
| OWASP-04 | No key-shaped string in a prompt file | OWASP LLM07 System Prompt Leakage | `sk-...` text in a prompt file |
| OWASP-05 | Model output is checked before it is used | OWASP LLM05 Improper Output Handling | a model answer that a screen or record uses with no check |
| OWASP-06 | Input limits stop runaway use | OWASP LLM10 Unbounded Consumption | no limit on input size or call count |
