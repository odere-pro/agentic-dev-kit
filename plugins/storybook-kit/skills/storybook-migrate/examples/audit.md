---
description: "Example run of the audit command for the skill storybook-migrate."
tags: [example, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Example: `python3 -m devkit_storybook.audit --root tests/fixtures/react-faults`

A test runs `python3 -m devkit_storybook.audit --root tests/fixtures/react-faults` from the plugin folder. It compares the output with this page.

```text
HIGH UP-11 src/Button.stories.tsx:7 this parameter is gone and has no effect: use globals.viewport.value, or initialGlobals in the preview
HIGH UP-17 package.json:6 --no-open is gone: remove it, because storybook dev does not open a browser now
MEDIUM QA-01 src/Card.tsx:1 no story file imports this component: add a story file next to it
MEDIUM QA-03 src/Button.stories.tsx:19 a fixed sleep makes the test slow and not stable: wait with findBy or waitFor
LOW QA-06 src/Button.stories.tsx:20 use canvas from the play context, not within(canvasElement)
guide: done interaction tests
guide: open accessibility tests: the addon is there, set a11y: { test: 'error' } in the preview
guide: open visual tests: add toMatchScreenshot in a Vitest browser test, storybook-addon-vis or @chromatic-com/storybook
guide: open tests in CI: run vitest --project=storybook in a workflow, a make target or a package script
guide: done docs addon
guide: open automatic docs: add tags: ['autodocs'] to the preview
guide: open MDX pages: add one .mdx page in a folder of the stories globs
audit: 2 high, 2 medium, 1 low, 5 guide items open
```

Exit code: 1.
