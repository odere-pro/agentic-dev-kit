.DEFAULT_GOAL := help
SHELL := /bin/bash
UV := uv run
COV_MIN ?= 85
COV_FILE_MIN ?= 80
TEST_WORKERS ?= 6
TEST_CPU_BUDGET ?= 210
TEST_WALL_CEILING ?= 120

.PHONY: help setup fmt lint type test test-run lint-code lint-structure lint-size lint-tests lint-links lint-drift lint-style lint-general lint-imports lint-shared coverage-files skills-lint pii-scan privacy-check secrets validate \
        skills-render check eval-plugin tag mutate mutation route ste-check ste-commits ste-suggest ste-amend-check ste-amend eval-ste test-workflows eval eval-chain eval-pair \
        type-hooks commit-lint verify-changed red-green slice-check slice-report evidence test-intent ai-inventory check-summary eval-record \
        skill-new skill-standard site-install site-dev site-check

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

setup: ## Install with uv
	uv sync

fmt: ## Format and safe lint fixes
	$(UV) ruff format .
	$(UV) ruff check --fix .

lint: ## ruff check and format check
	$(UV) ruff check .
	$(UV) ruff format --check .

type: type-hooks ## mypy strict
	$(UV) mypy

HOOK_PATH := $(CURDIR)/plugins/pii-guard/src:$(CURDIR)/plugins/reg-check/src:$(CURDIR)/plugins/house-rules/src:$(CURDIR)/plugins/eval-kit/src

HOOK_DIRS = $(sort $(patsubst %/,%,$(dir $(wildcard plugins/*/scripts/*.py))))

type-hooks: ## mypy strict, once per plugin scripts folder that holds a .py file (each has its own hooklib)
	@for d in $(HOOK_DIRS); do \
	  (cd $$d && MYPYPATH=$(HOOK_PATH) $(CURDIR)/.venv/bin/mypy --config-file $(CURDIR)/pyproject.toml \
	    --cache-dir $(CURDIR)/.mypy_cache/type-hooks/$$(basename $$(dirname $$d)) \
	    --explicit-package-bases --exclude 'x^' . >/dev/null) || { echo "type-hooks: $$d failed"; exit 1; }; \
	done; echo "type-hooks: ok"

test: ## Offline tests with a coverage gate and a CPU time budget; no sockets, no keys
	@env -u ANTHROPIC_API_KEY -u ROUTER_API_KEY -u OPENROUTER_API_KEY -u CLAUDE_PROJECT_DIR \
	  -u PYTHONDONTWRITEBYTECODE \
	  $(UV) python -m devkit_lints.time_budget --label "make test" \
	  --cpu $(TEST_CPU_BUDGET) --wall $(TEST_WALL_CEILING) -- $(MAKE) --no-print-directory test-run

test-run: ## The tests of make test without the budget: pytest on TEST_WORKERS workers, then test-workflows
	@$(UV) pytest -n $(TEST_WORKERS) --disable-socket --allow-unix-socket \
	  --cov --cov-report=term --cov-fail-under=$(COV_MIN) -q
	@$(MAKE) --no-print-directory test-workflows

test-workflows: ## Node tests of the team-build workflow (offline)
	@command -v node >/dev/null || { echo "test-workflows: node missing"; exit 1; }
	node --test plugins/team-build/workflows/

route: ## Pick regulation documents: make route APP=<app>
	$(UV) python -m devkit_regcheck route --app $(APP)

ste-check: ## STE findings for one file: make ste-check FILE=<md|source> [PROFILE=<name>] [VOCAB=1,8] [FORMAT=json]
	$(UV) python -m devkit_lints.ste_check $(FILE) $(if $(PROFILE),--profile $(PROFILE)) $(if $(VOCAB),--vocab $(VOCAB)) \
	  $(if $(FORMAT),--format $(FORMAT))

RANGE ?= main..HEAD
ste-commits: ## STE findings for commit messages: make ste-commits [RANGE=main..HEAD] [FORMAT=json]
	$(UV) python -m devkit_lints.ste_commit --range $(RANGE) $(if $(FORMAT),--format $(FORMAT))

ste-suggest: ## Profile and vocabularies of one file: make ste-suggest FILE=<file> [PROFILE=<name>] [FORMAT=json]
	$(UV) python -m devkit_lints.ste_check --suggest $(FILE) $(if $(PROFILE),--profile $(PROFILE)) $(if $(FORMAT),--format $(FORMAT))

ste-amend-check: ## Can HEAD be amended: no remote branch holds it and nothing is staged
	$(UV) python -m devkit_lints.ste_commit --amend-check

ste-amend: ## Check, then amend the message of HEAD from a file: make ste-amend MSG=<file>
	$(UV) python -m devkit_lints.ste_commit --amend $(MSG)

eval: ## Eval one model: make eval APP=<app> TASK=<mod:fn> MODEL=<ref> MODELS=<models.yaml> (opt-in, uses tokens)
	$(UV) python -m devkit_evals.run --app $(APP) --task $(TASK) --model $(MODEL) --models $(MODELS)

eval-chain: ## Eval one model chain: make eval-chain APP=<app> TASK=<mod:fn> CHAIN=<n> MODELS=<models.yaml> (opt-in, uses tokens)
	$(UV) python -m devkit_evals.run --app $(APP) --task $(TASK) --chain $(or $(CHAIN),$(PAIR)) --models $(MODELS)

eval-pair: eval-chain ## Same as eval-chain; PAIR is the run-1 name of CHAIN

eval-record: ## Add a row for each eval result to a record: make eval-record RESULT=<result.json> RECORD=<file.md> [DATE=YYYY-MM-DD]
	$(if $(RESULT),,$(error eval-record: give RESULT=<result.json>))
	$(if $(RECORD),,$(error eval-record: give RECORD=<file.md>))
	$(UV) python -m devkit_lints.eval_table $(RESULT) --record $(RECORD) $(if $(DATE),--date $(DATE),)

commit-lint: ## Commit message shape: make commit-lint RANGE=main..HEAD, or FILE=<message file>
	$(UV) python -m devkit_lints.commit_lint $(if $(RANGE),--range $(RANGE),--file $(or $(FILE),-))

verify-changed: ## Run the checks that match the change: make verify-changed [BASE=HEAD] [ARGS=--list|--all]
	$(UV) python -m devkit_lints.verify --base $(or $(BASE),HEAD) $(ARGS)

red-green: ## RED and GREEN lines of one requirement from the test record: make red-green REQ=<ID> [STAGE=red]
	$(UV) python -m devkit_lints.red_green_report --req $(REQ) $(if $(STAGE),--stage $(STAGE),)

slice-check: ## Slice size check: make slice-check BASE=HEAD REPORT=1, or ARGS=--budget, or ARGS="--plan <file>"
	$(UV) python -m devkit_lints.slice_check --base $(or $(BASE),HEAD) $(if $(REPORT),--report,) $(ARGS)

slice-report: ## Slice check in report mode (the gate prints the size, never fails): used by check
	@$(UV) python -m devkit_lints.slice_check --base HEAD --report | tail -1

evidence: ## Evidence page for a change: make evidence BASE=HEAD
	$(UV) python -m devkit_lints.evidence --base $(or $(BASE),HEAD)

test-intent: ## Test intent page for one app: make test-intent APP=<app>
	$(UV) python -m devkit_lints.intent --app $(APP)

mutation: ## Mutation score of one app: make mutation APP=<app> (slow, not in check)
	$(UV) python -m devkit_lints.mutation --app $(APP)

ai-inventory: ## AI inventory of the repo: make ai-inventory WRITE=1
	$(UV) python -m devkit_regcheck.ai_inventory $(if $(WRITE),--write,)

lint-code: ## No comments and no docstrings in Python code
	$(UV) python -m devkit_lints.lint_code

lint-structure: ## Feature folders have AGENTS.md, TODO.md and tests
	$(UV) python -m devkit_lints.lint_structure

.PHONY: lint-context
lint-context: ## Front matter, structure and context layer lints in one run (devkit_context check)
	$(UV) python -m devkit_context check

lint-size: ## Module lines and function complexity under the [lints] limits
	$(UV) python -m devkit_lints.lint_size

lint-tests: ## Test determinism and requirement ids
	$(UV) python -m devkit_lints.lint_tests

lint-links: ## Docs point at real links, fences, make targets, modules and paths
	$(UV) python -m devkit_lints.lint_links

lint-drift: ## Docs cite symbols or hashed lines, not bare line numbers
	$(UV) python -m devkit_lints.lint_drift

lint-style: ## Simplified Technical English on every Markdown file
	$(UV) python -m devkit_lints.lint_style

lint-general: ## No project-specific words in plugins/ and docs/
	$(UV) python -m devkit_lints.lint_general

lint-shared: ## Each plugin holds byte-equal copies of devkit_config and devkit_privacy, so it runs from its own folder
	$(UV) python -m devkit_lints.shared_copies

lint-imports: ## Plugin code uses the standard library only, hooks are python3 scripts, each module has a test
	$(UV) python -m devkit_lints.lint_imports

coverage-files: ## Each plugin module has COV_FILE_MIN coverage; reads the data of the last make test
	@mkdir -p out
	$(UV) coverage json -q -o out/coverage.json
	$(UV) python -m devkit_lints.coverage_files out/coverage.json --min $(COV_FILE_MIN)

skills-lint: ## Skills, agents and eval cases are consistent and at the skill standard; regulation skills match the registry
	$(UV) python -m devkit_lints.skill_lint
	$(UV) python -m devkit_lints.skill_standard
	$(UV) python -m devkit_regcheck.skills

pii-scan: ## PII-shaped strings outside synthetic data (counts only)
	$(UV) python -m devkit_privacy.scan

privacy-check: ## Counts-only privacy checks: PII scan, secrets, hidden files, GDPR rules
	$(UV) python -m devkit_privacy.check

secrets: ## gitleaks over the working tree
	@command -v gitleaks >/dev/null || { echo "secrets: gitleaks not installed, skipped"; exit 0; }; \
	gitleaks dir . --no-banner --redact

validate: ## claude plugin validate on the marketplace and on each plugin
	@command -v claude >/dev/null || { echo "validate: claude CLI missing"; exit 1; }
	claude plugin validate .
	@for p in plugins/*/; do claude plugin validate "$$p" || exit 1; done

skill-new: ## Make a skill at the skill standard, or add its missing parts: make skill-new SPEC=<spec.toml> [ARGS=--dry-run]
	$(if $(SPEC),,$(error skill-new: give SPEC=<spec.toml>))
	$(UV) python -m devkit_lints.skill_new --spec $(SPEC) $(ARGS)

skill-standard: ## Report each skill that is not at the skill standard: make skill-standard [SKILL=<plugin:name>]
	$(UV) python -m devkit_lints.skill_standard $(if $(SKILL),--skill $(SKILL),)

skills-render: ## Rewrite the regulation skills from the rule registry
	$(UV) python -m devkit_regcheck.skills --write

check: lint lint-code lint-structure lint-context lint-size lint-tests lint-links lint-drift lint-style lint-general lint-imports lint-shared type test coverage-files skills-lint slice-report pii-scan secrets validate check-summary ## The gate before every commit

SITE := ASTRO_TELEMETRY_DISABLED=1 pnpm --dir site

site-install: ## Install the packages of the site (needs Node 26 and pnpm)
	$(SITE) install --frozen-lockfile

site-dev: ## Start the site on this machine
	$(SITE) dev

site-check: ## Check the types of the site, build it and test it. Not in check
	$(SITE) typecheck
	$(SITE) build
	$(SITE) test

check-summary:
	@command -v gitleaks >/dev/null || echo "check: WARN secrets skipped (gitleaks not installed)"

mutate: ## Slow, not in check: mutation score of devkit_privacy
	cd plugins/pii-guard && $(UV) --project ../.. mutmut run >/dev/null
	@cd plugins/pii-guard && $(UV) --project ../.. mutmut results --all true \
	  | awk -F': ' 'NF > 1 {n++; if ($$NF == "killed") k++} END {printf "mutate: %d/%d killed (%.1f%%)\n", k, n, 100 * k / n}'

STE_MODEL ?= anthropic/claude-haiku-5.5
STE_RUNS ?= 1
STE_MAX_USD ?= 1
STE_KEYCHAIN ?= openrouter-api-key
STE_TAG ?= ste
STE_OUT = out/evals/ste/$(subst /,_,$(STE_MODEL))
STE_GIT_PATH ?= $(if $(wildcard /opt/homebrew/bin/git),/opt/homebrew/bin:)

eval-ste: ## Opt-in, uses tokens through OpenRouter: make eval-ste [STE_MODEL=..] [STE_RUNS=1] [STE_MAX_USD=1] [STE_TAG=ste] [CASE=<glob>] [KEEP=1]
	@key="$${OPENROUTER_API_KEY:-$$(security find-generic-password -s $(STE_KEYCHAIN) -w 2>/dev/null)}"; \
	  case "$$key" in sk-or-?*) ;; *) echo "eval-ste: set OPENROUTER_API_KEY or the keychain item $(STE_KEYCHAIN) to an sk-or- key"; exit 2;; esac; \
	  mkdir -p $(STE_OUT); \
	  ANTHROPIC_BASE_URL=https://openrouter.ai/api ANTHROPIC_AUTH_TOKEN="$$key" ANTHROPIC_API_KEY="" \
	  ANTHROPIC_DEFAULT_HAIKU_MODEL=$(STE_MODEL) PATH="$(STE_GIT_PATH)$$PATH" \
	  claude plugin eval plugins/house-rules --tag $(STE_TAG) --model $(STE_MODEL) --judge-model $(STE_MODEL) \
	  --runs $(STE_RUNS) --ablation none --concurrency 4 --max-cost-usd $(STE_MAX_USD) --no-publish \
	  --scaffold --trust-plugin --allow-tools Bash Edit Write $(if $(CASE),--case $(CASE)) $(if $(KEEP),--keep-temp) \
	  --output-dir $(STE_OUT) --json $(STE_OUT)/result.json; status=$$?; \
	  $(UV) python -m devkit_lints.eval_table $(STE_OUT)/result.json; exit $$status

EVAL_OUT = out/evals/$(PLUGIN)$(if $(MODEL),-$(subst /,_,$(MODEL)))

eval-plugin: ## Opt-in, uses tokens: make eval-plugin PLUGIN=reg-check [TAG=smoke] [RUNS=1] [MODEL=..] [CASE=<glob>] [ALLOW=Bash] [SCAFFOLD=1] [KEEP=1]
	@mkdir -p $(EVAL_OUT)
	@copy=$$($(UV) python -m devkit_lints.eval_copy plugins/$(PLUGIN) out/eval-plugins/$(PLUGIN)) || exit 2; \
	  claude plugin eval "$$copy" --tag $${TAG:-smoke} --runs $${RUNS:-1} --ablation none \
	  --concurrency 4 --max-cost-usd $${MAX_USD:-5} --no-publish --trust-plugin \
	  $(if $(MODEL),--model $(MODEL)) $(if $(CASE),--case $(CASE)) $(if $(ALLOW),--allow-tools '$(ALLOW)') $(if $(SCAFFOLD),--scaffold) $(if $(KEEP),--keep-temp) \
	  --output-dir $(EVAL_OUT) --json $(EVAL_OUT)/result.json; status=$$?; \
	  $(UV) python -m devkit_lints.eval_table $(EVAL_OUT)/result.json; exit $$status

tag: ## Tag every plugin at its manifest version, as <plugin>--v<version>
	@for p in plugins/*/; do n=$$(basename $$p); \
	v=$$($(UV) python -c "import json,sys;print(json.load(open(sys.argv[1]))['version'])" "$$p.claude-plugin/plugin.json"); \
	git tag -f -m "$$n $$v" "$$n--v$$v" && echo "tagged $$n--v$$v"; done
