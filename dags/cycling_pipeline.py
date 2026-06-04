"""
DAG du projet Big Data — Cyclisme Pro × Météo.

Pipeline end-to-end (Datalake) orchestré par Airflow :
  ingestion (2 sources REST) -> formatting (Spark) -> combination (Spark)
  -> machine learning -> indexing (Elasticsearch) -> dashboard (Kibana)
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

# Le code et le Data Lake sont montés ici par docker-compose (voir volumes)
PROJECT_DIR = "/opt/airflow/project"
SCRIPTS_DIR = f"{PROJECT_DIR}/scripts"

default_args = {
    "owner": "equipe-bigdata",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def job(script):
    return f"cd {PROJECT_DIR} && python3 {SCRIPTS_DIR}/{script}"


with DAG(
    "big_data_cycling_pipeline",
    default_args=default_args,
    description="Impact de la météo sur la performance en cyclisme professionnel",
    schedule_interval=timedelta(minutes=15),
    start_date=datetime(2026, 5, 31),
    catchup=False,
    tags=["cycling", "bigdata", "weather"],
) as dag:

    ingest_stages = BashOperator(
        task_id="ingest_cycling_stages",
        bash_command=job("ingestion/extract_stages.py"),
    )

    ingest_weather = BashOperator(
        task_id="ingest_weather_data",
        bash_command=job("ingestion/extract_weather.py"),
    )

    # Source à rafraîchissement quotidien (météo live des villes des Grands Tours)
    ingest_live_weather = BashOperator(
        task_id="ingest_live_weather",
        bash_command=job("ingestion/extract_live_weather.py"),
    )

    format_data = BashOperator(
        task_id="format_to_parquet",
        bash_command=job("transformation/format_to_parquet.py"),
    )

    combine_data = BashOperator(
        task_id="combine_stages_weather",
        bash_command=job("transformation/combine_data.py"),
    )

    ml_enrich = BashOperator(
        task_id="ml_enrich",
        bash_command=job("transformation/ml_enrich.py"),
    )

    index_to_es = BashOperator(
        task_id="index_to_elasticsearch",
        bash_command=job("indexing/index_to_elasticsearch.py"),
    )

    setup_kibana = BashOperator(
        task_id="setup_kibana_dashboard",
        bash_command=job("indexing/setup_kibana.py"),
    )

    # La météo historique dépend des étapes (villes + dates) ; la météo live
    # tourne en parallèle. Le dashboard attend les deux flux.
    ingest_stages >> ingest_weather >> format_data >> combine_data >> ml_enrich >> index_to_es
    [index_to_es, ingest_live_weather] >> setup_kibana
