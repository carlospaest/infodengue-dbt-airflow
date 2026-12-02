"""InfoDengue semanal: API -> BRONZE (python) -> SILVER/GOLD (dbt via Cosmos)."""
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import Asset, dag, task
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig, RenderConfig
from cosmos.constants import LoadMode, SourceRenderingBehavior, TestBehavior

DBT_DIR = "/opt/airflow/dbt/infodengue"
GOLD_READY = Asset("oracle://freepdb1/GOLD/FCT_DENGUE_WEEKLY")


@dag(
    schedule="0 7 * * 1",                     # segunda 07:00 (SP); o InfoDengue publica no fim de semana
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["infodengue", "dbt", "oracle"],
    doc_md=__doc__,
)
def infodengue_weekly():

    @task(retries=3, retry_exponential_backoff=True)
    def extract_infodengue():
        from ingestion.load_bronze import run_infodengue, epi_week_now, shift_weeks
        end = epi_week_now()
        # o InfoDengue revisa as últimas semanas, então recarrega a cada execução
        return run_infodengue(shift_weeks(end, 8), end)

    @task
    def extract_ibge():
        from ingestion.load_bronze import run_ibge
        return run_ibge()

    dbt_medallion = DbtTaskGroup(
        group_id="dbt_silver_gold",
        project_config=ProjectConfig(DBT_DIR, manifest_path=f"{DBT_DIR}/target/manifest.json", install_dbt_deps=False),
        profile_config=ProfileConfig(profile_name="infodengue", target_name="dev",
                                     profiles_yml_filepath=f"{DBT_DIR}/profiles.yml"),
        execution_config=ExecutionConfig(dbt_executable_path="/home/airflow/dbt_venv/bin/dbt"),
        render_config=RenderConfig(
            load_method=LoadMode.DBT_MANIFEST,
            test_behavior=TestBehavior.AFTER_EACH,
            source_rendering_behavior=SourceRenderingBehavior.WITH_TESTS_OR_FRESHNESS,
        ),
        operator_args={"install_deps": False},
    )

    gold_ready = EmptyOperator(task_id="gold_ready", outlets=[GOLD_READY])

    [extract_infodengue(), extract_ibge()] >> dbt_medallion >> gold_ready


infodengue_weekly()
