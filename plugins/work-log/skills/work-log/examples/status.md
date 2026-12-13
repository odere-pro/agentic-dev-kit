# Example: one row and the status

Add one row for a step that is done:

```bash
uv run devkit-worklog add --app my-app --ref AB-M4 --task "Mask account numbers" --tool "Claude Code" \
  --asked "A masking rule with tests" --got "A rule that missed short numbers" --decision changed \
  --why "The length check was wrong" --minutes 25 --ai-wrong "A test with a 6-digit number failed"
```

The status output is a sample:

```text
work-log my-app
prep      410 min (measured from claude-sessions until 2026-12-03T08:00:00+00:00)
build     95 min of 180 (from the last start)
total     505 min; logged in rows 80 min
musts     traced 6 of 12
rows      7; AI wrong 2; not delegated 3
gap       none
```
