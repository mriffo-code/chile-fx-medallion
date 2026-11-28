"""chile-fx-medallion: mindicador.cl -> S3 bronze -> Snowflake RAW -> dbt SILVER/GOLD.

Weekdays at 22:00 America/Santiago (after the Central Bank publishes the day's rates).
Order: extract (x5, mapped) -> load_bronze -> dbt_source_freshness -> dbt_build.
dbt_build runs every data test; a failing test fails the task and GOLD is never refreshed.
"""

from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, task

INDICATORS = ["uf", "dolar", "euro", "utm", "tpm"]
DBT = "cd /opt/airflow/transform && dbt"


@dag(
    dag_id="chile_fx_medallion",
    schedule="0 22 * * 1-5",
    start_date=pendulum.datetime(2026, 11, 1, tz="America/Santiago"),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["portfolio", "medallion", "snowflake"],
)
def chile_fx_medallion():
    @task(max_active_tis_per_dagrun=5)
    def extract(indicator: str, ds: str | None = None) -> str:
        """DQ gate #1 lives inside extract_to_bronze (Pydantic)."""
        from extract.indicators import extract_to_bronze

        return extract_to_bronze(indicator, ds)

    load_bronze = BashOperator(
        task_id="load_bronze",
        bash_command=(
            "cd /opt/airflow && python -m load.s3_to_stage"
            f" && {DBT} run-operation copy_into_raw --target prod"
        ),
    )
    dbt_source_freshness = BashOperator(
        task_id="dbt_source_freshness",
        bash_command=f"{DBT} source freshness --target prod",
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{DBT} build --target prod",
    )

    extract.expand(indicator=INDICATORS) >> load_bronze >> dbt_source_freshness >> dbt_build


dag = chile_fx_medallion()
