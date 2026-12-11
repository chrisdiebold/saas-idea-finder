.DEFAULT_GOAL := help
.PHONY: help setup lms run web worker doctor collect pipeline daily backup migrate test lint format check

IF := uv run ideafinder
# LM Studio's CLI; its installer puts it in ~/.lmstudio/bin, which may not be on PATH.
LMS := $(shell command -v lms 2>/dev/null || echo $(HOME)/.lmstudio/bin/lms)

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

setup: ## Install dependencies, migrate the database and run checks
	uv sync
	$(IF) db upgrade
	$(IF) doctor

lms: ## Start the LM Studio server (needed for extraction, naming and Summaries)
	@if [ -x "$(LMS)" ]; then "$(LMS)" server start; \
	else echo "lms not found: install LM Studio, or model steps will wait until it runs"; fi

run: lms ## Start LM Studio, then the web app (http://127.0.0.1:8765) and both workers
	$(IF) up

web: ## Start only the web app
	$(IF) web

worker: lms ## Start LM Studio, then only the workers
	$(IF) worker

doctor: ## Check config, database and workers
	$(IF) doctor

collect: ## Collect new Items now
	$(IF) collect

pipeline: lms ## Run the pipeline by hand: prefilter, extract, cluster, rank
	$(IF) prefilter
	$(IF) extract --threads 50
	$(IF) cluster
	$(IF) rank

daily: lms ## Run the full daily chain once
	$(IF) daily

backup: ## Back up the database to backups/
	$(IF) backup

migrate: ## Apply database migrations
	$(IF) db upgrade

test: ## Run the tests
	uv run pytest

lint: ## Check lint and formatting
	uv run ruff check .
	uv run ruff format --check .

format: ## Fix lint issues and format the code
	uv run ruff check --fix .
	uv run ruff format .

check: lint test ## Lint and test
