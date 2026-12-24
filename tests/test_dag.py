"""Checks the Airflow DAG file loads and has the right shape. Skipped when Airflow is not installed."""
from pathlib import Path

import pytest

pytest.importorskip("airflow")

DAG_FOLDER = Path(__file__).resolve().parents[1] / "dags"
EXPECTED = ["check_inputs", "clean", "validate_clean", "spatial_join", "validate_matches", "package_handoff"]


@pytest.fixture(scope="module")
def dagbag():
    try:  # Airflow 3
        from airflow.dag_processing.dagbag import DagBag
    except ImportError:  # Airflow 2
        from airflow.models import DagBag
    return DagBag(dag_folder=str(DAG_FOLDER))


def test_dag_file_has_no_import_errors(dagbag):
    assert dagbag.import_errors == {}


def test_dag_tasks_run_in_order(dagbag):
    dag = dagbag.dags["geopulse_daily"]
    assert [t.task_id for t in dag.topological_sort()] == EXPECTED


def test_dag_settings(dagbag):
    dag = dagbag.dags["geopulse_daily"]
    assert dag.catchup is False and dag.max_active_runs == 1
    assert dag.default_args["retries"] == 2
    assert "pipeline.run_pipeline --only spatial_join" in dag.get_task("spatial_join").bash_command
