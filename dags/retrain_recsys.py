from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator


with DAG(
    dag_id="retrain_ecom_recsys",
    schedule_interval="@weekly",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["recsys", "training"],
) as dag:
    train_model = BashOperator(
        task_id="train_top_popular_model",
        bash_command="cd /opt/airflow && python -m src.recsys_service.training",
    )

    train_model

