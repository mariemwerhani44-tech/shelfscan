# Deployment guide (step by step)

## 1. Local development (Windows PowerShell)
```powershell
git init; dvc init
dvc add data\raw
dvc remote add -d storage D:\dvc-storage        # or an S3 / Google Drive remote
git add data\raw.dvc .dvc .gitignore; git commit -m "Track dataset with DVC"
dvc push
docker compose up --build                       # backend :8000, frontend :3000, MLflow :5000
```
Train on Colab with `notebooks/02_training_colab.ipynb`, copy `best.onnx` and `metadata.json` into `models\`, then `dvc commit -f` (or `dvc repro` if you train locally).

## 2. Full MLOps stack (orchestration and monitoring)
```powershell
docker compose --profile mlops up --build
```
| Service | URL |
|---|---|
| App / API docs | http://localhost:3000 / http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Prefect UI | http://localhost:4200 |
| Prometheus (rules and alerts) | http://localhost:9090/alerts |
| Grafana (login admin / admin) | http://localhost:3001 |

One-time setup for drift monitoring, after the first model exists:
```powershell
python -m monitoring.make_reference --images data\raw\valid\images
```

## 3. CI/CD/CT on GitHub
1. Push the repository. `ci-tests.yml` runs on every push (lint, backend tests, ML pipeline tests, frontend build).
2. In **Settings > Environments** create `staging` and `production`. Add *required reviewers* to `production` for a manual approval.
3. Edit `configs/*.env`: replace `YOUR_GITHUB_USER`, and keep real tokens out of Git.
4. Push to `main`: `cd.yml` builds both images, pushes them to GHCR (`ghcr.io/<user>/shelfscan-backend:sha-xxxxxxx`), runs a **staging smoke test** (health, one prediction, latency), then waits for approval and moves the `production` tag to the tested images.
5. **Continuous Training:** add repository secrets `PREFECT_API_URL` (and `PREFECT_API_KEY` for Prefect Cloud). `ct.yml` then starts the retraining flow weekly, by hand, or on a `repository_dispatch` event (`new-data`, `metrics-degraded`).

## 4. Deploy to a server and roll back
On a machine with Docker, the repository and the model files:
```powershell
python scripts\deploy.py staging --tag sha-1a2b3c4      # pull, start, health check
python scripts\deploy.py prod --tag production
python scripts\deploy.py prod --rollback                # previous tag
```
`deploy.py` records the current and previous tag in `.deploy/`. A failed health check restarts the previous version automatically. To roll back the **registry tag** instead, run the *Rollback production* workflow with the tag to restore.

**Model rollback:** `retrain-model` keeps the last 5 serving models in `models/archive/` and restores the latest one if the API cannot reload.

## 5. Monitoring and maintenance
- Every prediction is a JSON line in `logs/predictions.jsonl` (request id, model version, image statistics, detections, latency). Errors are logged too.
- `monitor-model` runs hourly: it writes `monitoring/reports/drift.json` and an Evidently HTML report, and Prometheus exposes the drift share.
- Alert rules (`monitoring/prometheus/alerts.yml`): model not loaded, error rate, p95 latency, low confidence, data drift.
- Report for the course: `python -m monitoring.report` writes `docs/monitoring_report.md`.
- **Retraining procedure:** label recent production images, put them in `data/incoming/`, start `retrain-model/on-demand` in the Prefect UI, check the run in MLflow, then promote `staging` to `production`.
