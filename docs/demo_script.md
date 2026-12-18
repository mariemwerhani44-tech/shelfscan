# Live demo (10 minutes): ingestion, training, deployment, prediction, monitoring

Prepare before: `docker compose --profile mlops up --build`, a trained model in `models/`, `monitoring/reference.csv`, 20 to 60 labeled images ready outside `data/incoming/`, and tabs open for MLflow, Prefect, Grafana and GitHub Actions.

| Time | Do | Say |
|---|---|---|
| 0:00 | Show `docs/architecture.md` diagram | The five stages and which tool owns each |
| 1:00 | **Ingestion.** Copy labeled images into `data\incoming\`. In Prefect run `ingest-new-data/hourly` | New data goes to the train split only, duplicates are skipped, so there is no leakage |
| 2:30 | **Training.** `$env:PARAMS_FILE="params.demo.yaml"` for the orchestrator, then run `retrain-model/on-demand` in Prefect (demo config: 1 epoch). Show the task graph and logs | Retries, dependencies and failure hooks are handled by the orchestrator |
| 4:00 | **MLflow UI.** Open the new run: parameters, curves, `git_commit` and `data_version_md5` tags. Compare with the baseline run. Open the Models tab | Every run is traceable to its code and its data |
| 5:00 | **Quality gate and deployment.** Show the flow result (promoted or rejected, with the reason) and the `staging` alias | A candidate must pass the gate before it replaces anything |
| 6:00 | **Prediction.** Open `localhost:3000`, scan a shelf. Show `/docs` and `/health` (new `model_version`) | The API reloaded the model without a rebuild |
| 7:00 | **Monitoring.** Open Grafana: requests, latency, confidence. Show a line of `logs\predictions.jsonl` | Structured logs and metrics for each prediction |
| 8:00 | **Drift.** Scan several dark or blurry photos, run `monitor-model/hourly`, refresh Grafana (drift gauge) and Prometheus `/alerts` | Drift is detected on image statistics because production has no labels |
| 9:00 | **CI/CD.** Show the green GitHub Actions runs (CI, CD with staging smoke test) and the rollback workflow | Automatic tests, tested images, manual approval, rollback |
| 9:45 | Wrap up | What is automated, and what stays manual (labeling, production approval) |
