---
description: "Procedure, minimum versions, automigrations, blockers and rollback for the Storybook 11 upgrade."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Upgrade to Storybook 11

Bottom line: start from a clean commit, move one major at a time, and gate on story tests.

## Procedure

- Run `npx storybook@latest upgrade` at the repository root. The version after `storybook@` is the target. [SB-371]
- The command finds each project, updates packages, runs automigrations and then runs `doctor`. [SB-371]
- A gap of more than one major stops the upgrade. It names `npx storybook@<current+1> upgrade`. [SB-372]
- From 9.x or older, run `npx storybook@^10 upgrade` first. Version 11 no longer ships the older automigrations. [SB-302]
- Flags include `--yes`, `--force` (skips blockers), `--dry-run`, `--skip-automigrations` and `--config-dir <dirs...>`. [SB-373]
- `--features` has no valid value in 11.0.8. [SB-374]
- Automigrations edit mostly `.storybook`, story and MDX (Markdown with components) files. Search other source files by hand. [SB-371]
- A run with a failed or skipped migration ends in an error. Read `automigrations-summary.md` in the project root. [SB-375]
- An older command line tool writes exact versions. It keeps `^` or `~` only when its version equals the registry `latest`. [SB-376]
- In a monorepo, projects with shared dependencies move together. `STORYBOOK_PROJECT_ROOT` narrows detection. [SB-371]
- Outside Yarn 1, the command offers `dedupe` in a monorepo, and `--yes` accepts it. [SB-375]
- Version 11 writes `storybook.lock` with a checksum in the configuration folder. Do not edit the checksum by hand. [SB-377]

## What an unattended run changes

`CI=1 npx storybook@11.0.8 upgrade --yes` from 10.6.11 took 22 s in one run.

- It moved `storySort` to `storySorts` in main and `defaultViewport` to `initialGlobals`. [SB-378]
- It moved `componentSubtitle` to `docs.subtitle`. [SB-379]
- It added agent skills in `.claude/skills` and `.agents/skills`, `skills-lock.json` and a section in `AGENTS.md`. Review these. [SB-375]

## Minimum versions

- Node.js 22.12 or later. A release candidate of 22.12.0 does not count. [SB-380]
- TypeScript 5.9 or newer. JavaScript projects with React, Vue, Svelte or Web Components need it too. [SB-381]
- TypeScript 7.0 has no docgen support. Version 7.1 or later works for React and `@storybook/angular-vite` only. [SB-381]
- Vite 6.3, 7 or 8. [SB-382]
- React 18 or 19. Webpack 5.101.0 or later for Webpack frameworks. [SB-383, SB-384]
- Svelte 5. SvelteKit needs `@sveltejs/kit` 3 and Vite 8. [SB-385, SB-386]
- Next.js 15 or 16. [SB-387]
- Angular 21 or 22. `@storybook/angular-vite` also needs Vite 8. [SB-388]

## Blockers

- Blockers: old Node or dependencies, unmet peer packages, a major gap, Create React App preset and `@storybook/test-runner`. [SB-389]
- Also `legacyRootApi` (even `false`), removed vision values, package override entries and old Webpack renderer packages. [SB-389]

## Automigrations and codemods

- `npx storybook automigrate --list` and `npx storybook migrate --list` print the ids of the installed version. [SB-390]
- `upgrade --yes` skips opt-in migrations. Run each with `npx storybook automigrate <id>`. [SB-391]
- `angular-to-angular-vite` and `react-vite-to-tanstack-react` are opt-in. `nextjs-to-nextjs-vite` runs by default. [SB-392]
- `nextjs-to-nextjs-vite` leaves `webpackFinal`. Move it to `viteFinal`, and add `?raw` to direct `.md` imports. [SB-393]
- `csf-factories` converts Component Story Format (CSF) 3 to CSF Next, only on demand. [SB-390]
- `sidebar-filters`, `storybookPackageNameConflict` and `typescript-compiler-api` only print a notice. [SB-394]
- The codemods are `csf-2-to-3`, `find-implicit-spies` and `upgrade-deprecated-types`. [SB-395]
- `migrate` defaults to `--glob **/*.js`, so pass a TypeScript glob. A glob with no match exits 1. [SB-373]
- Remove `@storybook/codemod` from `package.json`, because it has no stable 11 release. [SB-396]
- `automigrate --renderer` no longer exists. [SB-373]

## Rollback

`upgrade` refuses a lower version, so restore the files. This worked from 10.6.11. [SB-371]

```bash
git clean -nd        # list the new files first
git restore .
git clean -fd
npm ci
```

- Start from a clean commit, or `git clean` deletes your own untracked files too. [SB-371]
