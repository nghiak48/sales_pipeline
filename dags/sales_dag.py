"""
sales_dag.py
------------
Runs every 3 hours:
  1. generate_data  – seed dims + insert ~50 new fact rows
  2. process_data   – detect high-value transactions and alert Telegram
"""

import sys
import logging
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

sys.path.insert(0, "/opt/airflow/scripts")

log = logging.getLogger(__name__)

DEFAULT_ARGS = {
    "owner":            "data_team",
    "retries":          1,
    "retry_delay":      timedelta(minutes=3),
    "depends_on_past":  False,
}


def run_generate(**_):
    from generate_data import build_dim_tables, build_fact_table
    build_dim_tables(n_customers=100, n_products=50, n_stores=10)
    build_fact_table(n_transactions=50)


def run_process(**_):
    from process_data import process_high_value_transactions
    count = process_high_value_transactions()
    log.info("Alerted %d high-value transaction(s).", count)


with DAG(
    dag_id="sales_pipeline",
    description="Generate sales data every 3 h and alert high-value transactions",
    default_args=DEFAULT_ARGS,
    start_date=datetime(2024, 1, 1),
    schedule_interval="0 */3 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["sales", "postgres", "telegram"],
) as dag:

    t1 = PythonOperator(task_id="generate_data", python_callable=run_generate)
    t2 = PythonOperator(task_id="process_data",  python_callable=run_process)

    t1 >> t2
