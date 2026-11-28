FROM apache/airflow:3.4.0-python3.12

ARG AIRFLOW_VERSION=3.4.0
ARG PYTHON_VERSION=3.12

# 1) Pipeline libs, resolved against the official Airflow constraints.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir \
      "apache-airflow==${AIRFLOW_VERSION}" \
      -r /tmp/requirements.txt \
      --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"

# 2) dbt in its own virtualenv (keeps dbt and Airflow dependency trees apart).
COPY requirements-dbt.txt /tmp/requirements-dbt.txt
RUN python -m venv /home/airflow/dbt-venv \
 && /home/airflow/dbt-venv/bin/pip install --no-cache-dir -r /tmp/requirements-dbt.txt

# Appended (not prepended) so `python` stays Airflow's interpreter while `dbt` resolves to the venv.
ENV PATH="${PATH}:/home/airflow/dbt-venv/bin" \
    PYTHONPATH="/opt/airflow"
