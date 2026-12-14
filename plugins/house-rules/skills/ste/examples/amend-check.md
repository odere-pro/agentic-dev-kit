---
description: "An example of the ste skill: the check before an amend."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: the check before an amend

A synthetic repository has one commit and no remote branch. The first command finds nothing that stops the amend.

```bash
uv run python -m devkit_lints.ste_commit --amend-check
```

```text
amend: ok
```

Exit code: 0.

After `git add` of one file, the same command stops the amend.

```text
amend: stop: there are staged changes
```

Exit code: 1.

If HEAD is on a remote branch, the line reads `amend: stop: HEAD is on a remote branch (<names>)`. If git fails, the command prints a note on the error stream and exits with code 2.
