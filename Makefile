# Windows: install make once with `scoop install make` (or use Git Bash).
TF = terraform -chdir=infra

.PHONY: up down test lint tf-init tf-plan tf-apply tf-destroy

up:
	docker compose up -d --build

down:
	docker compose down

test:
	python -m pytest -q

lint:
	ruff check . && ruff format --check .

tf-init:
	$(TF) init

tf-plan:
	$(TF) plan

tf-apply:
	$(TF) apply

tf-destroy:
	$(TF) destroy
