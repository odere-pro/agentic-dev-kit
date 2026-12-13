# Example: the scan on this repo

A test runs the same command on this repo and compares the output with this file.

```bash
uv run python -m devkit_privacy.scan
```

Output:

```text
pii-scan: 0 PII-shaped strings outside synthetic data
```

Exit code: 0.

The report of the skill for this result:

```text
check-privacy
1 pii-scan   0
2 secrets    0 leaks
3 hidden     0
4 gdpr       no regulations file
Result: no personal data found by these checks. This is not a compliance statement.
```
