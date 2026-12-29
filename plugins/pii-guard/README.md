---
description: "The guide to the plugin pii-guard: it stops personal data before it gets to the model."
tags: [readme, pii-guard]
timestamp: 2026-12-08T00:26:40Z
---

# pii-guard

Stops personal data before it reaches the model: prompt, write, read and output guards, and a counts-only repo scan.

## Use it

1. Start a new session and work as usual. Four hooks check your prompts, your files and the tool results. You start none of them.
2. If a hook blocks your prompt, replace the value with a token such as `[PNR-1]`. Then send the prompt again.
3. Before a commit, scan the project. Write this in Claude Code:

   ```text
   /pii-guard:check-privacy
   ```

4. Read the count of each check. A 0 means that the check found nothing. The report never shows a value.
5. If a test needs such text, put it in `tests/fixtures/` or `data/synthetic/`. To allow another folder, set `allowed_dirs` in the `[privacy]` table of `devkit.toml`.

## What it does

Four hooks run on every prompt, write, read and tool result. They stop a personnummer, an email address, a phone number or a bank identifier outside synthetic data before the model sees it. The `check-privacy` skill runs one command, `python -m devkit_privacy.check`. It reports counts and places, never values.

A bank identifier must pass a check, so a random code rarely counts:

| Kind | Shape | Check |
|---|---|---|
| `iban` | Country code, 2 check digits, up to 30 letters and digits, in upper or lower case | The length for the country and the mod-97 check number |
| `card` | 13 to 19 digits that start with 3, 4, 5 or 6, or 16 digits from 2221 to 2720 | Luhn check |
| `account` | 6 to 20 digits after a label such as "account no." or "kontonummer" | Luhn check for a bankgiro or plusgiro number |

A phone number has 9 or 10 national digits, in groups that a space or a hyphen separates. An 8-digit number counts only in the `0N-NN NN NN` form. A plain run of 10 digits is an `id`, unless it starts with 070, 072, 073, 076 or 079. A valid personnummer stays a `pnr`.

## Personnummer forms

The hooks, the scan and the mask find a personnummer in each common pasted form. The first part has 6 or 8 digits, and the last part has 4 digits.

| Between the two parts | Result |
|---|---|
| Nothing, a plus or a dash, such as a hyphen, an en dash or a minus sign | A valid number is a `pnr`. An invalid number is an `id` |
| 1 to 3 spaces or tabs, with or without a dash. A no-break space is also a space | A valid number is a `pnr`. Other text stays |

The search ignores invisible characters, such as a soft hyphen or a zero-width space. The mask replaces them together with the number.

These limits are known:

- About 0.7% of random pairs of a 6-digit number and a 4-digit number are also a valid personnummer. They count as `pnr`.
- About 10% of compact times in the form `YYYYMMDD HHMM` are also a valid personnummer. They count as `pnr`.
- A table row with a tab between a 6-digit and a 4-digit column follows the same rule. If the pair is a valid personnummer, one token replaces both cells.
- The search does not find a number with a line break, a slash or more than 3 spaces or tabs between the two parts. It also does not find a number with a space or a dash inside one part.

## Card forms

A card is one run of digits or a set of digit groups. One separator, a space or a hyphen, must separate all groups.

| Groups | Example of use |
|---|---|
| 4 digits in each group, and 1 to 4 digits in the last group. A fifth group has 1 to 3 digits | Most cards |
| 4, 6 and 5 digits, or 4, 6 and 4 digits | Cards of 15 or 14 digits |

The search tries a card at each group in a row of numbers. A year or a row number next to a card does not hide the card.

These limits are known:

- A row of numbers with 4 digits each can count as a `card`. This occurs in about 5% of random rows of 4 numbers and in about 22% of random rows of 8 numbers.
- The search does not find a card with two kinds of separator or with groups of a different size.
- The search does not find a card directly after a number and a hyphen, such as `2026-` and then a card with hyphens.

## Output hook

The output hook runs after the tool, so it cannot stop the output. It warns the user and tells Claude not to use the values. These limits are known:

- It does not find an email or a phone number directly after an escaped line break. That is a backslash and the letter `n`, for example in the output of `cat` for a JSON file.
- It does not find a phone number directly after a hyphen. An example is a phone number at the start of a removed line in a diff.
- The marker `pii-scan: synthetic` in any place of the output fields stops the alert for the full output. So the marker of one file can hide a value of a different file, for example in the diff of a full commit.
- A different decorator with a dot in its name, such as `app.route`, counts as an email on a context line of `grep`. Only `pytest.mark` and `pytest.fixture` do not count.

## Golden set

The test `test_golden.py` scores the `iban`, `card`, `account` and `phone` kinds against `tests/fixtures/golden_pii.jsonl`. The file holds 940 synthetic samples: 20 for each shape and for each hard negative. One seed makes it. Run `uv run python -m devkit_privacy.golden --write` to make it again. Each kind must have a precision of 0.96 or more and a recall of 0.98 or more. The test also scores 3 seeds that the file does not use.

Two limits are known and measured:

- Take an international bank account number (IBAN) with a bad check number. A digit group in it can count as a `phone` or a `card`, in about 0.4% of the samples.
- About 0.1% of plain mobile numbers are also a valid personnummer. They count as `pnr`.

## Settings

| Key in `[privacy]` | Use |
|---|---|
| `kinds` | The kinds that the hooks and the scan stop |
| `allowed_dirs` | Folder pairs where PII-shaped text is allowed |
| `allowed_paths` | Glob patterns of project paths where PII-shaped text is allowed, such as `uv.lock` or `tests/cassettes/*` |
| `allowlist` | A file of exact strings that the scan ignores |

## Needs

None. The hooks use the Python standard library only.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install pii-guard@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
