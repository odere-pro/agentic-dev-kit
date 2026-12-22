---
description: "Example run of the facts command for the skill storybook-migrate."
tags: [example, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Example: `python3 -m devkit_storybook.facts --root tests/fixtures/react-faults`

A test runs `python3 -m devkit_storybook.facts --root tests/fixtures/react-faults` from the plugin folder. It compares the output with this page.

```text
storybook: .
  version: 11.0.8 (declared, not installed)
  config: .storybook
  framework: @storybook/react-vite 11.0.8 (core, declared)
  addons: @storybook/addon-a11y, @storybook/addon-docs
  tools: vite 8.4.5 (declared), typescript 5.9.3 (declared)
  mismatch: none
  built-in skills: npx storybook skills <id>
  record: 11.0.8, same version
  read: references/react.md
  project rules: none
facts: 1 storybook
```

Exit code: 0.
