# PROGRESS — chile-fx-medallion

| Task | Status | Date | Notes |
|---|---|---|---|
| P0-T1 Human setup | done | 2026-11-27 | AWS new experience (project "Ready Set Build", account 396662007123, `aws login`, default profile). Snowflake trial in AWS_SA_EAST_1 (ABIFAZL-EY77394). GitHub: mriffo-code. Windows 11. |
| P0-T2 Scaffold | in progress | 2026-11-27 | Skeleton, .gitignore, .env.example, pre-commit (gitleaks, ruff), Makefile. |
| P0-T3 S3 via Terraform | written, not applied | 2026-11-27 | infra/: bucket in sa-east-1 (public access blocked, SSE, bronze/ expires 90 d) + role snowflake-s3-reader (trusts own account until P1-T3). |

## Decisions
- No IAM users/access keys: the new AWS experience uses `aws login` (12 h sessions).
- S3 for this project lives in **sa-east-1** to sit next to Snowflake (no cross-region transfer).
- Project 2 (clickstream-live) runs in **us-east-2**.
