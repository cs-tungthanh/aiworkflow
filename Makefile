# Entry point for the scripts in scripts/. Run `make help` for the list.
PYTHON ?= python3
DRY_FLAG := $(if $(DRY),--dry-run,)

.DEFAULT_GOAL := build
.PHONY: help build install uninstall status graph test clean conf\:statusline

help: ## Show this list
	@awk '/^[a-z\\:-]+:.*## / {split($$0, p, /: *## /); gsub(/\\/, "", p[1]); printf "  make %-16s %s\n", p[1], p[2]}' $(MAKEFILE_LIST)
	@echo "  add DRY=1 to install, uninstall or conf:statusline to print the actions without doing them"

build: ## Generate dist/ from skills/, personas/ and rules/ (default)
	@$(PYTHON) scripts/build.py build

install: ## Build, then symlink dist/ into the folders of each enabled tool
	@$(PYTHON) scripts/build.py install $(DRY_FLAG)

uninstall: ## Remove the links this checkout installed
	@$(PYTHON) scripts/build.py uninstall $(DRY_FLAG)

status: ## List what this checkout owns and what is off
	@$(PYTHON) scripts/build.py status

conf\:statusline: ## Point statusLine in ~/.claude/settings.json at the linked status line
	@$(PYTHON) scripts/build.py conf-statusline $(DRY_FLAG)

graph: ## Write dist/graph.html, the map of skills, personas and rules
	@$(PYTHON) scripts/graph.py

test: ## Run the tests for the scripts
	@$(PYTHON) -m unittest discover -s tests -v

clean: ## Delete dist/ and Python caches; installed links stay but break until the next make
	@rm -rf dist scripts/__pycache__ tests/__pycache__
	@echo "removed dist/, scripts/__pycache__ and tests/__pycache__; installed skills are broken until you run make"
