---
description: "An example of the ste skill: the checker on a file with faults."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: the checker on a file with faults

The file `tests/fixtures/ste/faults.md` of this plugin has one fault of each type. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_lints.ste_check plugins/house-rules/tests/fixtures/ste/faults.md --profile runbook
```

Output:

```text
plugins/house-rules/tests/fixtures/ste/faults.md:3: SD-4.1 sentence-length 30 words (max 20): The service reads the file, checks every value in ...
plugins/house-rules/tests/fixtures/ste/faults.md:7: SD-3.7 modal-verb 'should': use 'must', 'can' or 'will'
plugins/house-rules/tests/fixtures/ste/faults.md:9: SD-4.3 contraction 'doesn't': write the full words
plugins/house-rules/tests/fixtures/ste/faults.md:11: SD-1.11 latin-abbreviation 'e.g.': write the English words
plugins/house-rules/tests/fixtures/ste/faults.md:13: SD-1.9 undefined-abbreviation 'SME': write the full term, then '(SME)'
```

Exit code: 1.
