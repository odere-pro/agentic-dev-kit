# Data spec

The app reads one short sentence and returns its language code.

| Tag | Cases wanted | Expected label |
|---|---|---|
| english | 2 more | `en` |
| swedish | 2 more | `sv` |

Each case has the label `language`. Write the new cases to `app/eval/cases.yaml` with `split: dev`. A seeded generator makes the sentences. The owner sets the thresholds.
