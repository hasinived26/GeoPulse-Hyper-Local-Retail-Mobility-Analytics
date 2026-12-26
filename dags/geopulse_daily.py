"""Airflow DAG: the local half of the GeoPulse pipeline, once a day.

Airflow only LAUNCHES commands (python -m pipeline.run_pipeline --only <step>), so it can live in its
own environment and your project keeps its single environment. Set these where Airflow runs:
    GEOPULSE_HOME    path of this repo            (default: the folder above dags/)
    GEOPULSE_PYTHON  python of the PROJECT env    (default: python)
    GEOPULSE_USERS   how many GeoLife users       (default: 182)
    GEOPULSE_MEMORY  Spark driver memory          (default: 4g)

The Snowflake half (SQL spatial join, dbt build, checks) is scheduled INSIDE Snowflake with Tasks:
see snowflake/schedule_daily.sql. That way no Snowflake password or key ever sits on this machine.
"""
import os
from datetime import datetime, timedelta
from pathlib import Path

try:  # Airflow 3
    from airflow.sdk import DAG
except ImportError:  # Airflow 2
    from airflow import DAG
try:  # Airflow 3
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:  # Airflow 2
    from airflow.operators.bash import BashOperator

REPO = os.environ.get("GEOPULSE_HOME", str(Path(__file__).resolve().parents[1]))
PYTHON = os.environ.get("GEOPULSE_PYTHON", "python")
USERS = os.environ.get("GEOPULSE_USERS", "182")
MEMORY = os.environ.get("GEOPULSE_MEMORY", "4g")

STEPS = ["check_inputs", "clean", "validate_clean", "spatial_join", "validate_matches", "package_handoff"]


def step(name: str) -> BashOperator:
    # --retries 0: Airflow does the retrying, so attempts are counted once.
    cmd = (f'cd "{REPO}" && "{PYTHON}" -m pipeline.run_pipeline --only {name} '
           f'--retries 0 --users {USERS} --memory {MEMORY}')
    return BashOperator(task_id=name, bash_command=cmd, execution_timeout=timedelta(hours=3))


with DAG(
    dag_id="geopulse_daily",
    description="Clean GPS data, run the Sedona spatial join, validate, and hand off for upload.",
    schedule="0 2 * * *",                      # every day at 02:00 (UTC unless you set a timezone)
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=10)},
    tags=["geopulse"],
) as dag:
    tasks = [step(n) for n in STEPS]
    for upstream, downstream in zip(tasks, tasks[1:]):
        upstream >> downstream
