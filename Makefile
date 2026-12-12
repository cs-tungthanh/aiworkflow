# Entry point for the scripts in scripts/. Run `make help` for the list.
PYTHON ?= python3
DRY_FLAG := $(if $(DRY),--dry-run,)

.DEFAULT_GOAL := build
.PHONY: help build install uninstall status graph clean

help: ## Show this list
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "  make %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo "  add DRY=1 to install or uninstall to print the actions without doing them"

build: ## Generate dist/ from skills/, personas/ and rules/ (default)
	@$(PYTHON) scripts/build.py build

install: ## Build, then symlink dist/ into the folders of each enabled tool
	@$(PYTHON) scripts/build.py install $(DRY_FLAG)

uninstall: ## Remove the links this checkout installed
	@$(PYTHON) scripts/build.py uninstall $(DRY_FLAG)

status: ## List what this checkout owns and what is off
	@$(PYTHON) scripts/build.py status

graph: ## Write dist/graph.html, the map of skills, personas and rules
	@$(PYTHON) scripts/graph.py

clean: ## Delete dist/ and Python caches; installed links stay but break until the next make
	@rm -rf dist scripts/__pycache__
	@echo "removed dist/ and scripts/__pycache__; installed skills are broken until you run make"
