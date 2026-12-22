---
description: "Ranked review questions, with the evidence to collect, for faults in Storybook stories that code cannot judge."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Review checklist

Bottom line: review in rank order, and report a finding only with its evidence.

## 1. Broken or misleading stories

| Question | Evidence to collect | Cite |
|---|---|---|
| Does each story show the thing that its name promises? | A screenshot of the canvas beside the story name | [SB-313] |
| Does a decorator return the story in each branch? | The decorator code and a canvas screenshot | [SB-434] |
| Does a local toolbar value differ from the project default for no clear reason? | Each `globals` entry on a meta or story | [SB-433] |
| Does a green build stand in for a test? | The CI steps, and whether story tests run | [SB-347] |

## 2. Missing states

| Question | Evidence to collect | Cite |
|---|---|---|
| Does each visible component state have a story? | A list of component branches beside the story names | [SB-432] |
| Does `args` set each state, instead of a copy of the render code? | Stories that repeat markup | [SB-432] |
| Do stories cover the themes and viewports that users see? | Toolbar items and the projects in the test configuration | [SB-340] |

## 3. Tests that cannot fail

| Question | Evidence to collect | Cite |
|---|---|---|
| Does each story assert a visible element or an outcome? | Stories with no `play`, or a `play` with no `expect` | [SB-313] |
| Does each `play` await its `expect` and `userEvent` calls? | Calls without `await` | [SB-314] |
| Do tags remove stories from the run without a reason? | Each `!test` tag and `tags.exclude` entry | [SB-308] |
| Does the pixel tolerance hide a real change? | `threshold` and mismatch limits against a known change | [SB-331] |
| Does a setting hide unhandled errors? | `dangerouslyIgnoreUnhandledErrors` in parameters | [SB-316] |

## 4. Accessibility

| Question | Evidence to collect | Cite |
|---|---|---|
| Does the project fail on violations? | The `a11y.test` value at project, meta and story level | [SB-317] |
| Did someone lower the level to make a test pass? | The history of `a11y` parameters | [SB-312] |
| Do async or server components finish before the audit? | Violations in the browser beside the test result | [SB-457] |
| Do the rules match the level that the project promises? | `a11y.options.runOnly` | [SB-321] |

## 5. Docs

| Question | Evidence to collect | Cite |
|---|---|---|
| Does each subtitle still show after version 11? | `parameters.docs.subtitle` and the docs page | [SB-379] |
| Do argument default texts match the component defaults? | `table.defaultValue` beside the component code | [SB-406] |
| Do MDX (Markdown with components) pages have a check outside story tests? | The CI build step, because story tests mock these imports | [SB-307] |

## 6. Speed

| Question | Evidence to collect | Cite |
|---|---|---|
| Does one project for each theme multiply the run? | Test count for each project | [SB-340] |
| Does a CI build that only checks startup use `--test`? | The build command | [SB-341] |
| Does `isolate: false` hide a shared state fault? | The setting, and a run with isolation on | [SB-339] |

## 7. Structure

| Question | Evidence to collect | Cite |
|---|---|---|
| Do repeated wrappers belong in one decorator? | The same wrapper in several story files | [SB-434] |
| Do root test settings reach story tests by accident? | `setupFiles` and `environment` at the root | [SB-306] |
| Do stories import `storybook/internal/*` directly? | A search of story files | [SB-420] |
