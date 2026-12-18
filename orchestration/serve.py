"""Register the schedules with the Prefect server and keep serving them.

prefect server start          # UI on http://localhost:4200
python -m orchestration.serve
"""

from prefect import serve

from orchestration.flows import ingest_flow, monitor_flow, retrain_flow

if __name__ == "__main__":
    serve(
        ingest_flow.to_deployment(name="hourly", cron="0 * * * *"),
        monitor_flow.to_deployment(name="hourly", cron="15 * * * *"),
        retrain_flow.to_deployment(name="weekly", cron="0 3 * * 0"),
        retrain_flow.to_deployment(name="on-demand"),
    )
