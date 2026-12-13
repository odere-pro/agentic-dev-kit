# Makefile part for a project that uses the agentic-dev-kit plugins.
# Add this line to the project Makefile:   include path/to/devkit.mk
# DEVKIT_PYTHON runs a plugin module. With the plugin code on the path, set for example:
#   DEVKIT_PYTHON = env PYTHONPATH=<plugin>/src python3
# One plugin folder holds the modules of its own targets: house-rules, reg-check, pii-guard and work-log.
DEVKIT_PYTHON ?= uv run python
RANGE ?= main..HEAD

.PHONY: regcheck pii-scan privacy-check ste-check ste-commits ste-suggest ste-amend-check verify-changed red-green \
        slice-check acceptance verify worklog worklog-status worklog-render

regcheck: ## Regulation check: make regcheck REG=<document|all> APP=<app>
	$(DEVKIT_PYTHON) -m devkit_regcheck --reg $(REG) --app $(APP)

pii-scan: ## PII-shaped strings outside synthetic data (counts only)
	$(DEVKIT_PYTHON) -m devkit_privacy.scan

privacy-check: ## Counts-only privacy checks: PII scan, secrets, hidden files, GDPR rules
	$(DEVKIT_PYTHON) -m devkit_privacy.check

ste-check: ## STE findings for one file: make ste-check FILE=<md|source> [PROFILE=<name>] [VOCAB=1,8] [FORMAT=json]
	$(DEVKIT_PYTHON) -m devkit_lints.ste_check $(FILE) $(if $(PROFILE),--profile $(PROFILE)) $(if $(VOCAB),--vocab $(VOCAB)) \
	  $(if $(FORMAT),--format $(FORMAT))

ste-commits: ## STE findings for commit messages: make ste-commits [RANGE=main..HEAD] [FORMAT=json]
	$(DEVKIT_PYTHON) -m devkit_lints.ste_commit --range $(RANGE) $(if $(FORMAT),--format $(FORMAT))

ste-suggest: ## Profile and vocabularies of one file: make ste-suggest FILE=<file> [PROFILE=<name>] [FORMAT=json]
	$(DEVKIT_PYTHON) -m devkit_lints.ste_check --suggest $(FILE) $(if $(PROFILE),--profile $(PROFILE)) $(if $(FORMAT),--format $(FORMAT))

ste-amend-check: ## Can HEAD be amended: no remote branch holds it and nothing is staged
	$(DEVKIT_PYTHON) -m devkit_lints.ste_commit --amend-check

verify-changed: ## Run the checks that match the change: make verify-changed [BASE=HEAD] [ARGS=--list|--all]
	$(DEVKIT_PYTHON) -m devkit_lints.verify --base $(or $(BASE),HEAD) $(ARGS)

red-green: ## RED and GREEN lines of one requirement: make red-green REQ=<ID> [STAGE=red]
	$(DEVKIT_PYTHON) -m devkit_lints.red_green_report --req $(REQ) $(if $(STAGE),--stage $(STAGE),)

slice-check: ## Slice size check: make slice-check BASE=HEAD REPORT=1, or ARGS=--budget, or ARGS="--plan <file>"
	$(DEVKIT_PYTHON) -m devkit_lints.slice_check --base $(or $(BASE),HEAD) $(if $(REPORT),--report,) $(ARGS)

acceptance: ## Acceptance rows and approvals: make acceptance APP=<app> STRICT=1
	$(DEVKIT_PYTHON) -m devkit_worklog.acceptance --app $(APP) $(if $(STRICT),--strict,)

verify: acceptance ## Requirement to test to status: make verify APP=<app> STRICT=1

worklog: ## Work log: make worklog ARGS="status --app <app>"
	$(DEVKIT_PYTHON) -m devkit_worklog $(ARGS)

worklog-status: ## Work log state: make worklog-status APP=<app>
	$(DEVKIT_PYTHON) -m devkit_worklog status --app $(APP)

worklog-render: ## Write the work log page: make worklog-render APP=<app>
	$(DEVKIT_PYTHON) -m devkit_worklog render --app $(APP)
