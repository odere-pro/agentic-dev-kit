# pii-guard

Stops personal data before it reaches the model: prompt, write, read and output guards, and a counts-only repo scan.

## What it does

Four hooks run on every prompt, write, read and tool result. They stop a personnummer, an email address, a phone number or a bank identifier outside synthetic data before the model sees it.

A bank identifier must pass a check, so a random code rarely counts:

| Kind | Shape | Check |
|---|---|---|
| `iban` | Country code, 2 check digits, up to 30 letters and digits | Mod-97 check number |
| `card` | 13 to 19 digits that start with 3, 4, 5 or 6 | Luhn check |
| `account` | 6 to 20 digits after a label such as "account no." or "kontonummer" | Luhn check for a bankgiro or plusgiro number |

Set `[privacy] kinds` in `devkit.toml` to choose the kinds that the hooks and the scan stop. The `check-privacy` skill reports counts and places, never values.

## Needs

None. The hooks use the Python standard library only.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install pii-guard@agentic-dev-kit --scope project
```

The [marketplace README](../../README.md) shows the settings and the `devkit.toml` file.
