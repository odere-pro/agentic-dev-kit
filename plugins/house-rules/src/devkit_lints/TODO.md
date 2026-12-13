---
description: "Open items of devkit_lints."
tags: [todo, devkit_lints]
timestamp: 2026-12-12T12:00:00Z
---

# TODO: devkit_lints

**Bottom line:** 7 open items. Remove an item when it is done.

| Item | Why it is open | Who decides |
|---|---|---|
| `lint_links` D4 and absolute paths | `check_paths` reads `/v1/runs` and `../x` as repo paths, so an API route or a container path is a finding | owner |
| `lint_links` D3 placeholder skip | A template command such as `scripts/<script>.py` is a finding | owner |
| `commit_lint` identity from `git config` | The `identity_email` key puts an email in `devkit.toml`, and `pii-scan` then finds it | owner |
| `commit_lint` body rules | No check of `- item` body lines, a body word limit, a lower-case subject or plan ids | owner |
| `lint_tests` TL-04 and unittest asserts | TL-04 does not see `self.assert*` calls as asserts | owner |
| `lint_code` for other languages | The lint reads Python only. For other languages the reviewer checks the diff | owner |
| `skill_standard` in `make check` | Most of the old skills have a gap today. Add the check to the gate when each skill is at the standard | owner |
