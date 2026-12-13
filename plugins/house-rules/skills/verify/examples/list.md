# Example: the commands for a change

Three files changed in a synthetic project: a README, a source file and its test. The command prints the commands and runs none of them.

```text
verify: 3 files changed (README.md, src/calc/tests/test_total.py, src/calc/total.py)
make test
make lint
make type
make lint-code
make lint-size
make lint-imports
make lint-tests
make lint-style
make lint-links
```

Exit code: 0.
