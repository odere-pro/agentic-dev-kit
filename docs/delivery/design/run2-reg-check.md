---
description: "Design card: fix the 4 held items, check every model of a chain, and add the AI inventory."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: run 2, reg-check

Bottom line: fix the 4 held items, check every model of a chain, and add the AI inventory. Stream folder: `plugins/reg-check`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| RC-16 | HELD-1. Row `ehds` reads `inside_ehr` and `medical_purpose`. `inside_ehr` true and `medical_purpose` false gives `limited`. Both true gives `applies`. `inside_ehr` false gives `not now` |
| RC-17 | HELD-2. `Fields` adds the closed flag `incident_signal`. Row `nis2`: `essential_supplier` false gives `not now`. True with `incident_signal` true gives `applies`. True with `incident_signal` false gives `limited`. `skills/reg-router/references/profile.md` names the field |
| RC-18 | HELD-3. Row `iec-62366` reads `user_type`. `clinician` gives `applies`. Other values keep the scope rule (`if scope changes`) |
| RC-19 | HELD-4. `_load_models` runs the loader in a child `sys.executable` with `PYTHONPATH` from `[regcheck] loader_paths` (empty: `code_dirs`). An import error or a missing function gives status `ERROR` "loader not importable". A loader error on the file stays `FAIL` |
| RC-20 | `Status` adds `ERROR`. One `ERROR` gives exit 2, before the `FAIL` and `REVIEW` rules. The summary line counts `ERROR` |
| RC-21 | `chains.py` replaces `pairs.py`. Each member has chain number, position from 1, ref, model and route. The label is "chain N model P" |
| RC-22 | GDPR-10, GDPR-11 and IEC62304-01 check every member of every chain: `zdr: true` and `data_collection: deny` on each cloud route, host on `allowed_hosts`, fixed `id` |
| RC-23 | Run-1 `pairs:` entry N reads as chain N of 2 models. A file with `pairs:` and chains, or 2 chains with one number, gives `FAIL` with the line. No chain gives `SKIP` |
| RC-24 | `ai_inventory.py` (from the case-study `scripts/ai_inventory.py` at `d916220`) has its own pydantic schema with `extra="ignore"`. It imports no other plugin and no app package |
| RC-25 | The inventory page has one row per chain: role, chain, models in order, routes, open or closed weights, data class, owner role name. A role without chains gives one row for its `primary` |
| RC-26 | Inventory findings, exit 1: role without owner, chain ref not in `models`, `open_weights` not set, call site with an unknown role, provider import outside `gateway_factory`, page differs. Bad models file: exit 2 |
| RC-27 | `skill.md.tmpl` renders a "Tools" section from `Meta.tools`. The `ai-act` skill names `python -m devkit_regcheck.ai_inventory`. `skills.py` drift gives exit 1 |
| RC-28 | `Fields` adds the closed field `domain`: `medical`, `general`, `unknown`. Rows `pdl`, `mdr`, `ehds`, `hslf-fs`, `osl`, `iec-62304`, `iso-14971` and `iec-62366` are medical rows. A medical row gives `if scope changes` when `domain` is not `medical`, `unknown` included. Other rows do not read `domain` |
| RC-29 | The skill of each medical row says that it is for the medical domain only. The router skill lists `domain` in the fields of each medical row |
| RC-30 | AIA-06 passes when the README says what the tool does not do, in any domain: "does not" or "is not a". It names no domain |

## Shapes

Chain shape (eval-kit reads the same): `roles.<role>.chains."<n>": {models: [<ref>, ...], switch_after_s: [..], total_s: 10}`. A chain has 1 or more models. Numbers are unique in the file.

Data class: route `data_class` when set. Else `local` for a loopback host, `cloud zdr` for `zdr: true`, else `cloud`. Weights come from `models.<ref>.heritage.open_weights`.

New `[regcheck]` keys with defaults: `loader_paths = []`, `ai_inventory = "docs/ai-inventory.md"`, `gateway_call = "gateway.run"` (receiver name part, then method).

## Interfaces

- `python -m devkit_regcheck.ai_inventory --root R [--write]`: `--write` writes the page only when no other finding exists.
- Call sites: AST scan of `code_dirs` and each app `app_src`. The first argument is the role, a string or a module constant.
- Tests carry `@pytest.mark.req("RC-nn")`. Requirement IDs in fixtures use `AB-M1`. Fake model refs use `local/fake-a` and `cloud/fake-b`.
- Fixtures: `tests/fixtures/loader/` (good, bad import, bad file), demo `models.yaml` with a 3-model chain, demo `docs/ai-inventory.md`.

## Acceptance

- `uv run pytest plugins/reg-check -q -k "ehds or nis2 or iec_62366 or loader or error"`
- `uv run pytest plugins/reg-check -q -k "chain or pair"`
- `uv run pytest plugins/reg-check -q -k inventory`
- `uv run python -m devkit_regcheck.ai_inventory --root plugins/reg-check/tests/fixtures/demo`
- `uv run python -m devkit_regcheck route --root plugins/reg-check/tests/fixtures/demo --app app`
- `uv run python -m devkit_regcheck.skills`

## Integrate step adds

- `pyproject.toml`: script `devkit-ai-inventory = "devkit_regcheck.ai_inventory:main"`.
- `Makefile`: `ai-inventory` target (`$(UV) python -m devkit_regcheck.ai_inventory $(if $(WRITE),--write,)`).
- `marketplace.json`: reg-check version 0.4.0 (the worker sets it in `plugin.json`); description names chains and the AI inventory. `docs/migration.md`: row `ai-inventory` moves to reg-check. `devkit.toml`: no new key.
