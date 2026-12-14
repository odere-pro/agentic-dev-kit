---
description: "An example of the reg-review skill: answer and drift on a copy of the demo app."
tags: [example, reg-check, skills]
timestamp: 2026-12-13T20:57:59Z
---

# Example: answer and drift on a copy of the demo app

The commands run on a copy of the synthetic app in the folder `tests/fixtures/demo` of this plugin. Run them in a temporary copy, so the fixture stays clean. A test runs the same commands and compares the output with this file.

```bash
uv run python -m devkit_regcheck answer --root <copy> --app app --rule GDPR-08 --cite app/spec/README.md:3 --text "The tool only lists gaps. A person acts on each one."
```

Output:

```text
answered GDPR-08 app/spec/README.md:3#5a78f726 in app/docs/reg-review.md
```

Exit code: 0.

The answers file now holds one row. The sign-off cell is empty. A person fills it.

```text
| GDPR-08 | The tool only lists gaps. A person acts on each one. app/spec/README.md:3#5a78f726 | |
```

The check shows `ANSWERED` for the rule. Then the drift check:

```bash
uv run python -m devkit_regcheck drift --root <copy> --app app
```

Output:

```text
FRESH GDPR-08
drift: 1 fresh, 0 stale, 0 uncited.
```

Exit code: 0.
