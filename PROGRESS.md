# PROGRESS — chile-fx-medallion

| Task | Status | Date | Notes |
|---|---|---|---|
| P0-T1 Human setup | done | 2026-11-27 | AWS new experience (project "Ready Set Build", account 396662007123, `aws login`, default profile). Snowflake trial in AWS_SA_EAST_1 (ABIFAZL-EY77394). GitHub: mriffo-code. Windows 11. |
| P0-T2 Scaffold | done | 2026-11-28 | Skeleton, .gitignore, .gitattributes (LF), .env.example, pre-commit (gitleaks, ruff), Makefile, CI. Pushed to GitHub. |
| P0-T3 S3 via Terraform | done | 2026-11-28 | Bucket `chile-fx-medallion-f12a4e`, role `arn:aws:iam::396662007123:role/snowflake-s3-reader` (us-east-2; public access blocked, SSE, bronze/ expires 90 d; role trusts own account until P1-T3). |

## Decisions
- No IAM users/access keys: the new AWS experience uses `aws login` (12 h sessions).
- S3 was planned for sa-east-1 (next to Snowflake), but the Free plan SCP denies s3:CreateBucket outside the project region. The bucket lives in **us-east-2**; Snowflake (sa-east-1) reads it cross-region. Custom IAM roles ARE allowed.
- Project 2 (clickstream-live) runs in **us-east-2**.
