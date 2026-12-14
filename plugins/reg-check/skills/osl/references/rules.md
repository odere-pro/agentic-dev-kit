---
description: "A reference of the osl skill: Swedish secrecy law (OSL): rules."
tags: [reference, reg-check, skills]
timestamp: 2026-12-08T05:25:39Z
---

# Swedish secrecy law (OSL): rules

**Law or standard:** Offentlighets- och sekretesslagen (2009:400), health-care secrecy.

**Sources:** [OSL 2009:400, Riksdagen](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/offentlighets-och-sekretesslag-2009400_sfs-2009-400/)

Article numbers are a working baseline (checked 2026-12-08); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| OSL-01 | Traces hold no content | OSL 25 kap 1 § | `include_content=True`, or a tracing file that does not set `include_content=False` |
| OSL-02 | No variable in the message of a raise | OSL 25 kap 1 § | `raise ValueError(f"bad {note}")`: record text goes into an error message |
| OSL-03 | Secrecy holds across suppliers | OSL 25 kap, 10 kap 2 § | a supplier that sees record text and has no stated duty of secrecy |
