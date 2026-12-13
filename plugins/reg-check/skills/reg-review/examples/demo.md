# Example: drift on the demo app

The demo app has no answers file, so each count is 0. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_regcheck drift --root plugins/reg-check/tests/fixtures/demo --app app
```

Output:

```text
drift: 0 fresh, 0 stale, 0 uncited.
```

Exit code: 0.

One answer row with a pinned line:

```text
| GDPR-08 | A person confirms each finding in src/ui/confirm.py:42#1a2b3c4d before export. | name, date |
```
