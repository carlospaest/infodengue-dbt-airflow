"""Roda dentro da imagem do Airflow."""
try:  # Airflow >= 3.1
    from airflow.dag_processing.dagbag import DagBag
except ImportError:
    from airflow.models.dagbag import DagBag


def test_dag_imports_and_shape():
    bag = DagBag(dag_folder="/opt/airflow/dags")
    assert bag.import_errors == {}, bag.import_errors
    dag = bag.get_dag("infodengue_weekly")
    ids = set(dag.task_ids)
    assert {"extract_infodengue", "extract_ibge", "gold_ready"} <= ids
    assert any(t.startswith("dbt_silver_gold.fct_dengue_weekly") for t in ids)
    assert dag.max_active_runs == 1 and dag.catchup is False
