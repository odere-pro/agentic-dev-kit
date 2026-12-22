---
description: "Visual snapshot, CI, speed and sharding facts for Storybook 11 story tests."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Visual snapshots and CI

Bottom line: take and compare images in one pinned container, and run story tests in CI without a Storybook build.

## Choose a path

- The official path is the paid Chromatic service through `@chromatic-com/storybook`. It needs a cloud account and a project token. [SB-329]
- Storybook has no built-in local visual test. Its docs name one community addon, `storybook-addon-vis`. [SB-330]
- Vitest browser mode has `toMatchScreenshot([name], options)` with the `pixelmatch` comparator. Vitest marks it experimental. [SB-331]
- The Vitest addon has no snapshot test type. Use `composeStories` for document tree snapshots, because Storyshots is deprecated. [SB-332]

## toMatchScreenshot in a story

- In `play`, import `expect` from `vitest` and `page` from `vitest/browser`. This ran only in Vitest, not in `storybook dev`. [SB-331]
- The plugin turns off `api.allowWrite` in browser mode, so the default run fails with `Couldn't write file to fs`. [SB-305]
- Set `test.api.allowWrite: true` in the Storybook project configuration. [SB-305]
- The first run writes the reference and fails on purpose. The second run passes. [SB-331]
- With the variable `CI` set, Vitest writes no reference, so each run fails. Make the reference without it, or with `vitest --update`. [SB-331]
- Give each project its own `browser` object. Two projects with one shared object stop Vitest with `Cannot define a nested project`. [SB-460]
- A story file `src/Shot.stories.tsx` gives `src/__screenshots__/Shot.stories.tsx/shot-chromium-darwin.png`. [SB-331]
- Update references with `vitest --update`. Actual and difference images go under `.vitest/attachments/`. [SB-333]
- Vitest keeps the references of renamed or deleted tests. Remove them by hand. [SB-333]
- Defaults are `threshold` 0.1, `timeout` 5000 ms and zero mismatched pixels. With both mismatch limits set, the stricter one wins. [SB-331]
- The assertion retakes images until two match. Fix fonts and viewport, and mask dynamic content with `screenshotOptions.mask`. [SB-333]
- The plugin sets `screenshotFailures` to `false` unless you set it, so a failed story test leaves no image. [SB-305]

## Platform differences

- The reference file name holds `process.platform`, so macOS references do not satisfy Linux CI. [SB-334]
- Override the path with `browser.expect.toMatchScreenshot.resolveScreenshotPath`. [SB-334]
- Generate references only in one controlled environment, such as CI or a Playwright container image, not on laptops. [SB-335]
- Images from macOS and Linux differ, so developers and CI use the same pinned container. [SB-335]

## CI

- CI needs no built or served Storybook. Install, then run `vitest --project=storybook`. [SB-336]
- Use the image `mcr.microsoft.com/playwright:<version>-noble` with your Playwright version. The docs examples pin an older one. [SB-336]
- For story links on failures, publish Storybook and pass its address to the plugin option `storybookUrl`. [SB-337]
- A framework that renders on a server can have a fixed limit. Astro stops a development render after 5000 ms. [SB-156]
- Render one story before the browser starts, so that the first test does not pay for a cold server. [SB-156]

## Speed and sharding

- Shard with `vitest run --reporter=blob --shard=1/3` on each machine. Then run `vitest run --merge-reports`. [SB-338]
- Vitest splits test files, not tests. The partial reports are in `.vitest/blob/`. [SB-338]
- `isolate: false` makes runs faster, but stories then share module and window state. [SB-339]
- Run fewer tests with `--project` and `tags.exclude`. One project for each theme multiplies the test count. [SB-340]
- `storybook build --test` turns off docs, automatic docs, docgen, source maps and tree shaking. [SB-341]
- Set single `build.test` flags to override. `build.test.disabledAddons` replaces the default list. [SB-342]
- Early 11.0 releases roughly doubled test time in `test.projects` setups. Use 11.0.2 or later. [SB-343]
- Version 11.0.4 sizes the docgen worker memory from the machine, which makes docgen builds faster. [SB-344]
