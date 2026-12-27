---
description: "The site of the marketplace on GitHub Pages: an Astro app that reads the plugin files at build time."
tags: [agents, site]
timestamp: 2026-12-27T17:05:48Z
---

# site

**Bottom line:** This Astro app is the site of the marketplace. It reads the plugin files at build time, so a page never holds a second copy of a fact.

## Why

A user must find a plugin, a skill or a setting without a clone of the repo. The READMEs, the front matter and `marketplace.json` already hold these facts. The build stops when a fact is missing, so an old page cannot go live.

## How

| Path | What it holds |
|---|---|
| `src/catalog/` | The code that reads the repo. `catalog.ts` lists the plugins, the skills, the agents and the hooks. `documents.ts` reads a Markdown file and changes each relative link into a page of the site or a file on GitHub |
| `src/content/needs.ts` | One short line for each plugin: the need that it answers. This is the only plugin text that the site holds |
| `src/pages/` | The pages. `plugins/[plugin]/` makes one page for each plugin and one for each skill |
| `src/layouts/`, `src/components/` | The frame of the pages, the navigation, the search and the command block |
| `tests/` | `site.test.ts` reads the built pages and the repo files. `documents.test.ts` tests the links and the sections |

- **Commands:** `make site-install`, `make site-dev` and `make site-check`. They need Node 26 and pnpm. `make check` does not run them.
- **Publish:** `.github/workflows/pages.yml` runs `make site-check` on each pull request. A push to `main` also publishes the site.
- **New plugin:** add its line to `src/content/needs.ts`. The build stops without it.
- **New hook event:** add its words to `MOMENTS` in `src/catalog/catalog.ts`.
- **Settings page:** it shows the sections of the root `README.md` that `src/pages/settings.astro` names. If you rename one of these headings, change the name there too.
- **Components:** they come from `@odere-pro/ui-components-kit-astro`. Before you change a page, use the skills of `astro-kit`.
- **Spaces:** `compressHTML: true` in `astro.config.mjs` keeps the space of a line break before a link or a code word. The default of Astro removes it. A test finds a joined word.
- **Address:** the site is in the folder `/agentic-dev-kit/` of its host. Make each internal link with `to()` from `src/site.ts`.
