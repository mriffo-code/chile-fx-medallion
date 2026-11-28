"""DAG integrity test. Runs where Airflow is installed (the Airflow container);
skipped in local/CI environments without Airflow."""

import runpy

import pytest

# "airflow.sdk", not "airflow": the repo's airflow/ folder (Dockerfile) shadows the bare name
pytest.importorskip("airflow.sdk")


def test_dag_loads_with_expected_shape():
    dag = runpy.run_path("dags/chile_fx_medallion.py")["dag"]
    assert dag.dag_id == "chile_fx_medallion"
    assert set(dag.task_ids) == {"extract", "load_bronze", "dbt_source_freshness", "dbt_build"}
    assert dag.catchup is False
    assert dag.default_args["retries"] == 2
    assert dag.get_task("dbt_build").upstream_task_ids == {"dbt_source_freshness"}
