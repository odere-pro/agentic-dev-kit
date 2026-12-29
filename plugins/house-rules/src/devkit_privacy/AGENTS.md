---
description: "PII policy, mask, bank and personal number checks, and the repo scan."
tags: [agents, devkit_privacy]
timestamp: 2026-12-12T12:00:00Z
---

# devkit_privacy

**Bottom line:** One PII policy serves the hooks and the repo scan. Only kinds and counts leave this package, never values.

## Why

PII must not reach the model. Each kind has a check, so a random code or digit run rarely counts.

## How

| File | What it holds |
|---|---|
| `policy.py` | What counts and where it is allowed. Default kinds: valid personal identity number, email, phone, IBAN, payment card and labelled account number. Allowed: `[privacy] allowed_dirs`, globs in `[privacy] allowed_paths`, text with `pii-scan: synthetic` in its first 3 lines, and strings in the allowlist file. `kinds_in` replaces each allowlisted string with a line break, so the numbers on its two sides do not join |
| `pnr.py` | Swedish personal identity numbers and coordination numbers. The date must exist (day + 60 for a coordination number) and the last digit passes the Luhn check. `SPACES` and `DASHES` list the characters that can separate the two parts. `INVISIBLE` lists the characters that the search ignores, and the match includes them |
| `bank.py` | IBAN (ISO 13616 shape, length for the country, mod-97), payment card (13 to 19 digits, Luhn) and labelled account numbers. A card is one run of digits, or groups of 4 with a shorter last group, or the groups 4-6-5 and 4-6-4, with one kind of separator. A row of shorter numbers, such as rates in a log, is thus not a card. `NUMBER_ROW_RE` finds one full row of numbers, and `_card` tries a card at each group of the row. A number before or after a card thus does not hide it |
| `mask.py` | Masks PII before a model call. Values become stable tokens such as `[PNR-1]`. Each form of one personal number gets the same token. If a space or a tab separates the two parts, only a valid number is masked. Without one, an invalid number becomes an `id`. An email needs a letter, digit or underscore before the `@`, so a decorator on a diff line (`+@pytest.mark`) does not count. The names `pytest.mark` and `pytest.fixture` are not an email domain, so a decorator on a context line of `grep` does not count. Such a line has a line number and a hyphen before `@pytest.mark`. A different decorator with a dot in its name, such as `app.route`, looks the same as an email there and still counts. `find_pii` replaces each token with a line break, so the numbers on its two sides do not join |
| `fence.py` | Untrusted text on its way into a prompt. Adapted from the `application/untrusted.py` module of an earlier app (MIT) |
| `scan.py` | Finds PII-shaped strings in a repo outside synthetic data. Prints counts and places. Exit 1 on a finding |
| `check.py` | The `check-privacy` command. Runs the PII scan in process, then `gitleaks`, the hidden tracked files and the GDPR rules of `reg-check` as commands. It prints one table of counts and the `file:line` and kind of each finding, never a value. It does not import `devkit_regcheck`: it finds the package with `find_spec` and runs it as a separate process. When the package is not on the path, it looks for the `src` folder of an installed `reg-check` next to its own plugin: `../reg-check/src` in this repo, or the highest version folder `../../reg-check/<version>/src` in the plugin cache. It then runs the package from that folder. When neither is found, the step prints `skipped: reg-check not installed`. The GDPR step runs only when an app holds the file that `[regcheck] regulations` names, read through `devkit_config` with the same default. A step that cannot run prints `skipped:`. A function takes the command runner, so tests use a fake. Exit 0 no finding, 1 a finding, 2 bad input |
| `golden.py` | Writes the golden set `tests/fixtures/golden_pii.jsonl` with one seed. Each line has `text`, `kind` and `case`. A `none` line is a hard negative |
| `names.txt` | First names for the name kind of the mask |

- **Copies:** `pii-guard` holds the source. `reg-check` and `house-rules` hold a byte-equal copy of this folder in their own `src/`. Change the source, then copy the folder. `make lint-shared` fails when a copy differs.
- **Run:** `uv run pytest plugins/pii-guard/src/devkit_privacy`: runs the tests of this folder.
- **Tests:** `test_*.py` next to the modules. Each file with PII-shaped text has `# pii-scan: synthetic` on line 1.
