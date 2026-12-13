# Example: the summary lines on the demo app

The commands run on the synthetic app in the folder `tests/fixtures/demo` of this plugin. A test runs the same commands and compares the output with this file.

```bash
uv run python -m devkit_regcheck --root plugins/reg-check/tests/fixtures/demo --reg all --app app
uv run python -m devkit_regcheck drift --root plugins/reg-check/tests/fixtures/demo --app app
```

The last line of each output:

```text
regcheck: PASS 34, REVIEW 20, SKIP 7; no violations found by these 34 checks.
drift: 0 fresh, 0 stale, 0 uncited.
```

The report of the skill for this result:

```text
compliance-review on app
fail: none
warn: none
review open: 20    stale: 0
not declared but applies: none
no violations found by these 34 checks
```
