import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator

# Add the project root (parent of this file's directory) to sys.path so that
# `config` and `src` can be imported regardless of the current working directory.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import API_BASE_URL, DB_CONFIG, LOCATIONS
from src.extract import extract_all_locations
from src.load import load_all_data
from src.transform import transform_all_data

default_args = {
    "owner": "data_engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
}


def extract_task(**context):
    """Airflow task for extraction."""
    raw_data = extract_all_locations(API_BASE_URL, LOCATIONS)
    context["task_instance"].xcom_push(key="raw_data", value=raw_data)
    return len(raw_data)


def transform_task(**context):
    """Airflow task for transformation."""
    raw_data = context["task_instance"].xcom_pull(task_ids="extract", key="raw_data")
    transformed = transform_all_data(raw_data)

    # Convert DataFrames to dict for XCom
    transformed_dict = {
        "current": transformed["current"].to_dict("records"),
        "hourly": transformed["hourly"].to_dict("records"),
    }
    context["task_instance"].xcom_push(key="transformed_data", value=transformed_dict)
    return True


def load_task(**context):
    """Airflow task for loading."""
    import pandas as pd

    transformed_dict = context["task_instance"].xcom_pull(
        task_ids="transform", key="transformed_data"
    )

    transformed_data = {
        "current": pd.DataFrame(transformed_dict["current"]),
        "hourly": pd.DataFrame(transformed_dict["hourly"]),
    }

    results = load_all_data(transformed_data, DB_CONFIG)
    return results


with DAG(
    dag_id="weather_pipeline",
    default_args=default_args,
    description="Daily weather data pipeline",
    schedule="0 6 * * *",  # Run at 6 AM daily
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["weather", "etl"],
) as dag:

    extract = PythonOperator(
        task_id="extract",
        python_callable=extract_task,
    )

    transform = PythonOperator(
        task_id="transform",
        python_callable=transform_task,
    )

    load = PythonOperator(
        task_id="load",
        python_callable=load_task,
    )

    # Define dependencies
    extract >> transform >> load
