# PROGRESS — chile-fx-medallion

| Task | Status | Date | Notes |
|---|---|---|---|
| P0-T1 Human setup | done | 2026-11-27 | AWS new experience (project "Ready Set Build", account 396662007123, `aws login`, default profile). Snowflake trial in AWS_SA_EAST_1 (ABIFAZL-EY77394). GitHub: mriffo-code. Windows 11. |
| P0-T2 Scaffold | done | 2026-11-28 | Skeleton, .gitignore, .gitattributes (LF), .env.example, pre-commit (gitleaks, ruff), Makefile, CI. Pushed to GitHub. |
| P0-T3 S3 via Terraform | done | 2026-11-28 | Bucket `chile-fx-medallion-f12a4e`, role `arn:aws:iam::396662007123:role/snowflake-s3-reader` (us-east-2; public access blocked, SSE, bronze/ expires 90 d; role trusts own account until P1-T3). |
| P1-T1 Docker Compose: Airflow 3 + Postgres | done | 2026-11-28 | Airflow 3.4.0 (py3.12) standalone + LocalExecutor, postgres:16.16 with healthcheck, `dbt` service (profile `dev`). `~/.aws` mounted read-only. Verify: `curl` localhost:8080 -> 200, postgres healthy. |

## Decisions
- No IAM users/access keys: the new AWS experience uses `aws login` (12 h sessions).
- S3 was planned for sa-east-1 (next to Snowflake), but the Free plan SCP denies s3:CreateBucket outside the project region. The bucket lives in **us-east-2**; Snowflake (sa-east-1) reads it cross-region. Custom IAM roles ARE allowed.
- Project 2 (clickstream-live) runs in **us-east-2**.
- **P1-T1:** the official `ghcr.io/dbt-labs/dbt-snowflake` image is stale (latest tag 1.9.0, repo archived). The `dbt` service reuses the Airflow image instead, with dbt-core 1.12.7 + dbt-snowflake 1.12.5 in an isolated venv (`/home/airflow/dbt-venv`), so the same pinned dbt runs in Airflow tasks and in `make dbt`.
- **P1-T1:** Airflow-side libs (boto3/botocore 1.43.117, pydantic 2.14.2, requests 2.34.2, amazon provider 9.39.0) are pinned to the official constraints-3.4.0 file; dbt sits in its own venv to avoid dependency clashes.
- **P1-T1:** the Postgres metadata DB password defaults to `airflow` (local Docker network only, port not published); override it with `AIRFLOW_DB_PASSWORD` in `.env`.
