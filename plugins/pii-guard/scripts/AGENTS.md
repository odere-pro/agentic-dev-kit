---
description: "Hooks of pii-guard: stop PII before it reaches the model."
tags: [agents, scripts]
timestamp: 2026-12-12T12:00:00Z
---

# scripts

**Bottom line:** Four hooks stop PII in the prompt, in a read, in a write and in tool output.

## Why

Claude Code runs these hooks with the plugin folder as the only import path. So each hook uses the standard library and its own plugin only. Each message names kinds and keys, never values.

## How

| File | What it holds |
|---|---|
| `prompt_pii_guard.py` | UserPromptSubmit. Stops a prompt with PII. The user sees the kinds and can put synthetic data in a file under `<app>/data/synthetic/` |
| `read_pii_guard.py` | PreToolUse on Read and Bash. Stops a read of a file with PII outside synthetic data. For Bash it scans the files that print commands name |
| `pii_guard.py` | PreToolUse on Write, Edit and MultiEdit. Stops PII-shaped text outside the allowed places of `devkit_privacy.policy` |
| `output_pii_alert.py` | PostToolUse. The output already reached the model, so it warns the user and tells Claude not to repeat, keep or send the values. It searches the strings, the keys and the numbers of the output as one text, with a line break between them. So a value at the start of a line counts. The marker `pii-scan: synthetic` in any place of the output fields stops the alert for the full output, so the marker of one file can hide a value of a different file. In a plain text output the marker counts only in the first 3 lines |
| `hooklib.py` | The shared edge. Package imports happen inside `policy()`, so a missing module is an error inside `main`, not a crash |

- **Fail mode:** the gate hooks fail closed. An internal error denies with one reason.
- **Tests:** `pii_hooks_test.py` runs each hook as Claude Code does.
