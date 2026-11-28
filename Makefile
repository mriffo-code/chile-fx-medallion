# Windows: install make once with `scoop install make` (or use Git Bash).
TF = terraform -chdir=infra

.PHONY: up down logs ps dbt load build dq-demo test lint tf-init tf-plan tf-apply tf-destroy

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

# bronze (S3) -> internal stage (PUT new files) -> RAW.INDICATORS (COPY INTO); idempotent
load:
	docker compose exec airflow python -m load.s3_to_stage
	docker compose --profile dev run --rm dbt run-operation copy_into_raw

build:
	docker compose --profile dev run --rm dbt build --target prod

# DQ gate #2 demo: inject a negative USD value into RAW -> build must FAIL before GOLD
dq-demo:
	docker compose --profile dev run --rm dbt run-operation dq_demo --args "{action: insert}"
	-docker compose --profile dev run --rm dbt build --target prod
	docker compose --profile dev run --rm dbt run-operation dq_demo --args "{action: delete}"
	docker compose --profile dev run --rm dbt build --target prod --full-refresh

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
