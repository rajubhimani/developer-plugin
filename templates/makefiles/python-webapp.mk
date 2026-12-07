# Standard targets for a Python web app (uv). See the project-make skill.
.PHONY: help install format lint test check check-env align build run migrate migration docker-build clean

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install dependencies from uv.lock
	uv sync

format: ## Format the code
	uv run ruff format .

lint: ## Lint and type-check without changing files
	uv run ruff format --check .
	uv run ruff check .
	uv run pyright

test: ## Run tests
	uv run pytest

check: align check-env lint test ## Gate before reporting work done

check-env: ## Settings, .env.example and cluster config name the same variables
	python3 scripts/check_env.py

align: ## Check the project follows the plugin guidelines (tests/alignment)
	python3 -m unittest discover -s tests/alignment -p 'test_*.py'

build: ## Build the package
	uv build

run: ## Run the app on port 8000 (reloads on change)
	uv run uvicorn --factory {{package}}.main:create_app --reload --port 8000

# Migrations use the Alembic config built in src/{{package}}/migrate.py (there is no
# alembic.ini, so plain `alembic` commands do not work). Both read APP_DATABASE_URL;
# start the database first: docker compose up -d db
migrate: ## Apply every migration to APP_DATABASE_URL
	uv run python -m {{package}}.migrate

migration: ## New migration from model changes: make migration MSG="add users" [EMPTY=1]
	@test -n "$(MSG)" || { echo 'usage: make migration MSG="what it changes" [EMPTY=1 for a hand-written one]'; exit 1; }
	uv run python -m {{package}}.migrate new "$(MSG)" $(if $(EMPTY),--empty,)

docker-build: ## Build the container image
	docker build --target runtime -t {{name}}:local .

clean: ## Remove build output and caches
	rm -rf dist build .pytest_cache .ruff_cache .mypy_cache
