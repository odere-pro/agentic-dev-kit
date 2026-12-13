# reg-review

Answers the open review rows of a regulation check from the files that they name.

## What it does

Code lists the open rows and finds each stale answer. The model reads the named files and writes one answer row with `file:line` for each rule. A person signs off.

## Commands

```bash
uv run python -m devkit_regcheck --reg all --app <app>
uv run python -m devkit_regcheck drift --app <app>
```

## Code

| Module | Test |
|---|---|
| `src/devkit_regcheck/__main__.py` | `src/devkit_regcheck/test_regcheck.py` |
| `src/devkit_regcheck/drift.py` | `src/devkit_regcheck/test_drift.py` |

## Evals

- `reg-review-trigger`

## References and examples

- [references/answers-file.md](references/answers-file.md) gives the shape of an answer row and the drift rules.
- [examples/demo.md](examples/demo.md) shows the drift output on the demo app and one answer row.

## Limits

The model writes the answer text and the row. No code checks that the answer is true. A person confirms each row.
