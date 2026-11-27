# chile-fx-medallion

Batch medallion pipeline for Chilean financial indicators (UF, USD/CLP, EUR/CLP, UTM, TPM):
**Airflow (Docker) → S3 bronze → Snowflake → dbt (silver/gold, tested) → Power BI**.

> Work in progress — see [PROGRESS.md](PROGRESS.md).
