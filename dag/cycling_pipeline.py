from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import os

PROJECT_DIR = "/opt/airflow/dags/Projet-BIG-DATA-cyclisme-"
SCRIPTS_DIR = os.path.join(PROJECT_DIR, "scripts")
WORKING_DIR = PROJECT_DIR

default_args = {
    "owner": "kevin",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    "big_data_cycling_pipeline",
    default_args=default_args,
    description="Pipeline End-to-End : Ingestion, Transformation et Indexation des donnees Cyclisme",
    schedule_interval=timedelta(minutes=15),
    start_date=datetime(2026, 5, 31),
    catchup=False,
    tags=["cycling", "bigdata"],
) as dag:

    ingest_strava = BashOperator(
        task_id="ingest_strava_activities",
        bash_command=f"cd {WORKING_DIR} && python3 {SCRIPTS_DIR}/ingestion/extract_activities.py",
    )

    ingest_weather = BashOperator(
        task_id="ingest_weather_data",
        bash_command=f"cd {WORKING_DIR} && python3 {SCRIPTS_DIR}/ingestion/extract_weather.py",
    )

    format_data = BashOperator(
        task_id="format_to_parquet",
        bash_command=f"cd {WORKING_DIR} && python3 {SCRIPTS_DIR}/transformation/format_to_parquet.py",
    )

    calculate_pure_power = BashOperator(
        task_id="calculate_pure_power",
        bash_command=f"cd {WORKING_DIR} && python3 {SCRIPTS_DIR}/transformation/combine_data.py",
    )

    index_to_es = BashOperator(
        task_id="index_to_elasticsearch",
        bash_command=f"cd {WORKING_DIR} && python3 {SCRIPTS_DIR}/indexing/index_to_elasticsearch.py",
    )

    [ingest_strava, ingest_weather] >> format_data >> calculate_pure_power >> index_to_es
