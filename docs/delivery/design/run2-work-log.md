---
description: "Design card: copy `work-log` from the regkit marketplace without a change in behaviour, then add acceptance, approval and the approval guard."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: run 2, work-log

Bottom line: copy `work-log` from the regkit marketplace without a change in behaviour, then add acceptance, approval and the approval guard. Stream folder: `plugins/work-log`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| WL-01 | Copy `regkit-claude-marketplace/plugins/work-log` as it is. Package `devkit_worklog`, command `devkit-worklog`. It reads `devkit.toml [worklog]` only, through `devkit_config` |
| WL-02 | `regkit` gives `devkit` in code, tests, skill and README. Example IDs `R-M4` give `AB-M4`. Each copied test gets `@pytest.mark.req("WL-nn")` |
| WL-03 | `plugin.json`: version 0.2.0, author `odere-pro`, `dependencies: ["pii-guard"]`, license `MIT` (owner point: the source says `UNLICENSED`) |
| WL-04 | `[worklog] acceptance` has the default `{app}/spec/acceptance.yaml`. `config.py` adds the key to `DEFAULTS` |
| WL-05 | `acceptance.py` (from the case-study `scripts/verify_acceptance.py` at `d916220`) calls `devkit_worklog.trace` in process, with no child `devkit-worklog` |
| WL-06 | A Must ID holds `[worklog] must_marker`. A `traced` Must row with no `approved_by` and `approved_on` gives `intent not approved` |
| WL-07 | Default: the unapproved IDs print as warnings, exit 0. `--strict` (Makefile `STRICT=1`): exit 1 on one unapproved ID. A bad YAML file: exit 2. A missing file counts as no approval |
| WL-08 | `approve.py` asks one question per pending ID. `a` approves, `n` clears, `s` skips, `q` stops. Roles: tester, owner, tech lead. Tests inject the answers and the date |
| WL-09 | `scripts/approval_guard.py` blocks a Write, Edit or MultiEdit that changes `approved_by` or `approved_on` in a file that matches `[worklog] acceptance` (`{app}` is one folder). Other fields pass |
| WL-10 | `scripts/hooklib.py` is this plugin's own copy. The root is `APPROVAL_GUARD_ROOT`, else `CLAUDE_PROJECT_DIR`, else the current folder. A hook error blocks one time only |
| WL-11 | `hooks/hooks.json`: `Stop` runs `activity.py` as before. `PreToolUse` with matcher `Write\|Edit\|MultiEdit` runs `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/approval_guard.py"` |
| WL-12 | Skill `work-log` names `devkit-worklog`, `acceptance` and `approve`. It states that no agent fills `approved_by`. Its eval case stays |
| WL-13 | On Python older than 3.11, `approval_guard.py` blocks with the reason `python-too-old`. `activity.py` writes the same reason to stderr and exits 0. Each checks the version before an import that needs 3.11 |

## Interfaces

- `python -m devkit_worklog.acceptance --app A [--strict]` prints the trace table with the intent status.
- `python -m devkit_worklog.approve --app A [--role R] [--all]` writes `approved_by` and `approved_on` for the person at the terminal.
- Hooks use the standard library only and run as `python3`. They import only from `plugins/work-log/scripts/`.
- Hook tests feed JSON on stdin to a child `python3`. A test that imports a hook in process removes `hooklib` from `sys.modules` first and puts its own `scripts/` first on `sys.path` (monkeypatch). Each plugin has a `hooklib` copy.
- Sources: `scripts/approve.py`, `scripts/test_approve.py`, `scripts/test_verify_acceptance.py`, `.claude/hooks/approval_guard.py`, `.claude/hooks/approval_guard_test.py`, `.claude/hooks/hooklib.py`.

## Acceptance

- `PYTHONPATH=plugins/work-log/src uv run pytest plugins/work-log -q`
- `PYTHONPATH=plugins/work-log/src uv run python -m devkit_worklog --help`
- `uv run python -m devkit_lints.skill_lint --root plugins/work-log`
- `claude plugin validate plugins/work-log`
- `! grep -rnIw regkit plugins/work-log`

## Integrate step adds

- `pyproject.toml`: hatch package `plugins/work-log/src/devkit_worklog`; `plugins/work-log/src` in pytest `pythonpath` and mypy `mypy_path`; `devkit_worklog` in ruff `known-first-party`; script `devkit-worklog = "devkit_worklog.__main__:main"`.
- `pyproject.toml` mypy: when 2 `hooklib.py` copies clash, exclude the plugin `scripts/` folders and add a `type-hooks` target that runs mypy once per plugin `scripts/`.
- `Makefile`: `acceptance` (`APP`, `STRICT`), `approve` (`APP`, `ROLE`, `ALL`), `worklog` (`devkit-worklog $(ARGS)`).
- `marketplace.json`: entry `work-log`, version 0.2.0, source `./plugins/work-log`.
- `docs/migration.md`: rows for `work-log`, `approve`, `verify_acceptance` and `approval_guard`.
