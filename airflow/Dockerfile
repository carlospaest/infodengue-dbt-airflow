# DAG + ingestão + projeto dbt + manifest.json (o Cosmos lê o manifest, sem dbt ls a cada parse)
FROM apache/airflow:3.3.2-python3.12

USER airflow
RUN pip install --no-cache-dir "apache-airflow==3.3.2" "astronomer-cosmos==1.16.0" "oracledb==26.1.0"

# venv separado para o dbt
RUN python -m venv /home/airflow/dbt_venv \
 && /home/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-core==1.12.7 dbt-oracle==1.12.0 oracledb==26.1.0

COPY --chown=airflow:root ingestion /opt/airflow/ingestion
COPY --chown=airflow:root dbt /opt/airflow/dbt/infodengue
COPY --chown=airflow:root airflow/dags /opt/airflow/dags
RUN rm -rf /opt/airflow/dbt/infodengue/target /opt/airflow/dbt/infodengue/logs \
 && cd /opt/airflow/dbt/infodengue \
 && DBT_PROFILES_DIR=. /home/airflow/dbt_venv/bin/dbt parse --no-partial-parse

ENV PYTHONPATH=/opt/airflow
