# chile-fx-medallion

A production-style **batch medallion pipeline** for Chile's daily financial indicators (UF, USD/CLP, EUR/CLP, UTM, TPM).
Airflow extracts the series from the public mindicador.cl API, a **Pydantic gate** stops bad payloads before they reach the S3 bronze layer,
Snowflake loads the raw JSON with an idempotent `COPY INTO`, **dbt** models it into tested SILVER and GOLD layers (20 data tests + freshness),
and Power BI reads only GOLD through a read-only role. Everything runs locally in Docker Compose, the infrastructure is Terraform, and the cloud cost is **$0 cash**.

![Power BI dashboard](delivery/dashboard.png)

## Architecture
```mermaid
flowchart LR
  A[mindicador.cl API] -->|extract + Pydantic gate #1| B[S3 bronze/ JSON]
  B -->|load: PUT new files| S[Snowflake internal stage]
  S -->|COPY INTO, idempotent| C[(RAW.INDICATORS)]
  C -->|dbt + tests, gate #2| D[(SILVER)]
  D -->|dbt + tests| E[(GOLD)]
  E -->|REPORTER role, Import| F[Power BI]
  O[Airflow 3 in Docker] -.orchestrates.-> A & S & D & E
```

| Layer | What lives there |
|---|---|
| **Bronze** (S3) | Raw API payload, one file per indicator per run date: `bronze/indicator=…/year=…/dt=….json`. Expires after 90 days. |
| **RAW** (Snowflake) | `RAW.INDICATORS(src_file, loaded_at, payload VARIANT)`, one row per bronze file. |
| **SILVER** | `stg_indicators`: incremental merge, typed and deduplicated (latest load wins). |
| **GOLD** | `dim_indicator`, `fct_indicator_daily` (value, previous value, % change), `mart_fx_monthly` (avg/min/max/stddev, MoM %). |

**Separation of concerns:** extract knows nothing about the warehouse, load is pure `PUT` + `COPY`, all business logic is in dbt, and Power BI only presents.

## Run in 3 commands
Prerequisites (one time): Docker Desktop, `aws login`, the Snowflake objects from [`transform/snowflake_setup.sql`](transform/snowflake_setup.sql), and key pairs from `python scripts/gen_snowflake_keys.py`.
```bash
cp .env.example .env      # fill S3_BUCKET and SNOWFLAKE_ACCOUNT
make up                   # Airflow UI at http://localhost:8080 (admin password is in `docker compose logs airflow`)
docker compose exec airflow airflow dags trigger chile_fx_medallion
```
Other targets: `make test`, `make lint`, `make load`, `make build`, `make dq-demo`, `make tf-plan`.

## Data quality
**Gate #1, extract (Pydantic):** every point must have `valor > 0` and the series must be non-empty. On failure the task raises with the error count and **nothing lands in S3**. Covered by unit tests (valid, empty series, negative value, HTTP 500).

**Gate #2, transform (dbt, 20 tests):**
- SILVER: unique (indicator_code, obs_date), not_null on every column, accepted values for the 5 indicator codes, `value > 0`.
- GOLD: unique / not_null keys, `relationships` fact → dimension, unique combinations.
- Singular test: USD/CLP never moves more than 10% in a day.
- Source freshness on `raw.indicators`: warn after 2 days, error after 4.

**The gate in action (`make dq-demo`):** a USD row with value `-1` is inserted straight into RAW, bypassing gate #1 as a manual load or a buggy backfill would. `dbt build` then fails in SILVER (`accepted_range`: 1 failing row) and **skips every GOLD model** (`PASS=10 ERROR=1 SKIP=13`), so Power BI never sees the bad value. In Airflow the `dbt_build` task fails, retries, and the run is marked failed. Removing the row and rebuilding brings it back to `PASS=24 ERROR=0`.

## Cost
| Service | Usage | Cost |
|---|---|---|
| S3 (us-east-2) | ~50 KB/day of JSON, 90-day expiry | Free tier |
| Snowflake | X-Small warehouse, `AUTO_SUSPEND = 60`; whole build day ≈ 0.36 credits | 30-day trial credits |
| Airflow | Local Docker (no MWAA) | $0 |
| Power BI | Desktop, Import mode | $0 |

## Notable decisions
- **Snowflake reads S3 through an internal stage, not a storage integration.** The AWS Free plan applies a resource control policy that denies `s3:*` and `sts:*` to principals outside the AWS organization, so Snowflake cannot assume a cross-account role. The load step copies only new bronze files with our own AWS session and then runs `COPY INTO`. The storage integration and IAM role stay in code for a paid-plan swap.
- **No passwords:** Snowflake service users (`DBT_USER`, `PBI_USER`) use RSA key pairs, as Snowflake now requires for service users. AWS uses `aws login` sessions, with no access keys anywhere.
- **Secrets:** read from `.env` and `.secrets/` (both git-ignored); a gitleaks pre-commit hook and CI scan block leaks.
- **Pinned versions:** Airflow 3.4.0 with its official constraints, dbt-core 1.12.7, dbt-snowflake 1.12.5, Postgres 16.16.

## What I'd change at scale
- **Orchestration:** managed Airflow (MWAA or Astronomer) and **Cosmos** to render each dbt model and test as its own Airflow task, for retries and lineage at model level.
- **Storage:** Apache **Iceberg** tables on S3 (Snowflake-managed or Glue catalog), so bronze/silver are open-format and queryable by other engines.
- **Load:** a storage integration + Snowpipe (event-driven) instead of `PUT`, once the account allows cross-account access.
- **CI/CD:** `dbt build` against an ephemeral schema on every PR, plus slim CI (`state:modified+`).
- **Observability:** dbt artifacts → elementary or a dbt test-results table, with alerts on failure.

Progress log and every decision: [PROGRESS.md](PROGRESS.md). Power BI build guide: [delivery/POWERBI_GUIDE.md](delivery/POWERBI_GUIDE.md). History for 2023–2025 is backfilled from the CMF Bancos API (`extract/cmf_history.py`, same Pydantic gate and bronze format), because mindicador.cl's past-year endpoints are unreliable. The report uses two AppSource visuals: **Deneb** (Vega-Lite charts) and **HTML Content** (KPI cards); Power BI Desktop downloads them on first open.


## More

- Streaming companion project: [clickstream-live](https://github.com/mriffo-code/clickstream-live)
- LinkedIn posts: [LINKEDIN_POSTS.md](https://github.com/mriffo-code/clickstream-live/blob/main/docs/LINKEDIN_POSTS.md)
