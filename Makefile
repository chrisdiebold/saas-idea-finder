.DEFAULT_GOAL := help
.PHONY: help setup lms run web worker doctor collect pipeline daily backup migrate test lint format check

IF := uv run ideafinder
# LM Studio's CLI; its installer puts it in ~/.lmstudio/bin, which may not be on PATH.
LMS := $(shell command -v lms 2>/dev/null || echo $(HOME)/.lmstudio/bin/lms)
# The LM Studio models config/models.yaml asks for.
MODELS := $(shell sed -n 's/.*provider: lmstudio, model: \([^}]*\)}.*/\1/p' config/models.yaml | sort -u)

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

setup: ## Install dependencies, migrate the database and run checks
	uv sync
	$(IF) db upgrade
	$(IF) doctor

# Models are loaded explicitly: LM Studio's on-demand loading keeps only the last model it
# loaded, so the embedding model would evict the chat model in the middle of a run.
lms: ## Start the LM Studio server and load the app's models
	@if [ ! -x "$(LMS)" ]; then \
		echo "lms not found: install LM Studio, or model steps will wait until it runs"; exit 0; fi; \
	"$(LMS)" server start && \
	for m in $(MODELS); do \
		if "$(LMS)" ps | grep -q "^$$m "; then echo "$$m: already loaded"; \
		else "$(LMS)" load "$$m" --yes; fi; \
	done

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
