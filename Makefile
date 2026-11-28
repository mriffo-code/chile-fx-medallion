# Windows: install make once with `scoop install make` (or use Git Bash).
TF = terraform -chdir=infra

.PHONY: up down logs ps dbt test lint tf-init tf-plan tf-apply tf-destroy

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f airflow

ps:
	docker compose ps

# usage: make dbt ARGS="debug"
dbt:
	docker compose --profile dev run --rm dbt $(ARGS)

test:
	python -m pytest -q

lint:
	python -m ruff check . && python -m ruff format --check .

tf-init:
	$(TF) init

tf-plan:
	$(TF) plan

tf-apply:
	$(TF) apply

tf-destroy:
	$(TF) destroy
