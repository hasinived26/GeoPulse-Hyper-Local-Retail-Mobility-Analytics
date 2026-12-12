"""GeoPulse daily run: refresh the local results, then build and test the dbt models in Snowflake.
Set GEOPULSE_HOME to the project folder (default: /opt/geopulse). Requires dbt profile 'geopulse'.
This DAG was written for the project plan's automation step and has not been run on a live Airflow server."""
import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

HOME = os.environ.get("GEOPULSE_HOME", "/opt/geopulse")

with DAG(
    dag_id="geopulse_daily",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["geopulse"],
) as dag:
    local_pipeline = BashOperator(
        task_id="local_pipeline",
        bash_command=f"cd {HOME} && python -c \"from local_pipeline.local_pipeline import main; main('data_mock','output_mock')\"",
    )
    dbt_run = BashOperator(task_id="dbt_run", bash_command=f"cd {HOME}/dbt_geopulse && dbt run")
    dbt_test = BashOperator(task_id="dbt_test", bash_command=f"cd {HOME}/dbt_geopulse && dbt test")

    local_pipeline >> dbt_run >> dbt_test
