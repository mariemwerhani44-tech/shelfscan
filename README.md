# ShelfScan

Detect book spines on a shelf photo, read them and identify the books.
Stack: YOLOv8 (ONNX Runtime) + RapidOCR + Open Library, FastAPI, React, DVC, MLflow, Prefect, Docker, GitHub Actions, Prometheus, Grafana, Evidently.

Used for two courses: **Advanced Deep Learning** (model + app) and **MLOps** (full lifecycle). Architecture: [docs/architecture.md](docs/architecture.md).

## Repository layout
```
src/            data (dataset checks, ingestion, EDA), features, models (train, evaluate, registry), utils
backend/        FastAPI service (+ tests, Dockerfile)      frontend/   React app (nginx image)
orchestration/  Prefect flows and decision logic            monitoring/ drift, report, Prometheus, Grafana
tests/          unit tests for ML components, flows, infra  notebooks/  EDA + Colab training
configs/        dev / staging / prod environment files      docs/       architecture, deployment, demo script
scripts/        deploy + rollback, CT trigger               training/   training/orchestration Dockerfile
params.yaml     every tunable value                         dvc.yaml    prepare -> train -> evaluate
```

## Quick start
```powershell
# 1. data (Roboflow "Book Spines", YOLOv8 format) into data\raw, then
pip install -r requirements-dev.txt
python -m src.data.dataset                  # leakage check
python -m src.data.eda                      # exploratory analysis
# 2. train on Colab: notebooks/02_training_colab.ipynb  (or: dvc repro, on a GPU machine)
# 3. put best.onnx + metadata.json in models\
docker compose up --build                   # app :3000, API :8000, MLflow :5000
docker compose --profile mlops up --build   # + Prefect :4200, Prometheus :9090, Grafana :3001
```
Full instructions: [docs/deployment.md](docs/deployment.md). Live demo plan: [docs/demo_script.md](docs/demo_script.md).

## Tests
```powershell
pytest                       # ML pipeline: data, features, registry, drift, deployment, Prefect flows
cd backend; pytest           # API: unit + integration (real ONNX Runtime, latency, metrics, logs)
```

## MLOps specification coverage
Status: **Tested** = executed in the sandbox where this was built; **Written** = files provided and syntax-checked, but not run (needs Docker, GitHub or a GPU).

| Requirement | Where | Status |
|---|---|---|
| Git structure, README, `.gitignore`, branches | layout above; branching: `main` (protected), `develop`, `feature/*` via pull requests | Written |
| EDA, reproducible features | `src/data/eda.py`, `notebooks/01_eda.ipynb`, `src/features/` | Tested |
| DVC data and artifacts, remote | `data/raw.dvc`, `dvc.yaml`, [deployment guide](docs/deployment.md) | Written (needs your data and remote) |
| Baseline models, MLflow tracking, Model Registry, staging and promotion | `src/models/train.py`, `registry.py` | Registry **Tested** (file store); training **Written** (needs GPU and data) |
| Cross-validation | not used: object detection with a fixed train / val / test split | Not applicable |
| DVC pipeline + `params.yaml`, training Docker image | `dvc.yaml`, `params.yaml`, `training/Dockerfile` | Written |
| Unit tests of data, features, model | `tests/` | Tested |
| Prediction API, integration tests, Swagger | `backend/` | Tested |
| Orchestration (Prefect): schedules, dependencies, errors | `orchestration/` | Ingest and monitor flows **Tested**; retrain flow **Written** (needs training) |
| CI | `.github/workflows/ci-tests.yml` | Written (same commands tested locally) |
| CD: build, staging, production, registry | `cd.yml`, GHCR, `rollback.yml`, `scripts/deploy.py` | Deploy and rollback logic **Tested**; workflows **Written** |
| CT: retraining on new data or degradation | `ct.yml`, `monitor-model` flow, `scripts/trigger_ct.py` | Decision logic **Tested**; workflow **Written** |
| dev / staging / prod environments | `configs/*.env`, `docker-compose.deploy.yml`; staging is a smoke-test environment on the CI runner | Written |
| Rollback strategy | image tag (`deploy.py`, workflow), model files (`models/archive`), API reload keeps old model on failure | **Tested** |
| Structured logs, performance metrics | `backend/app/monitoring.py` (JSON lines + `/metrics`) | Tested |
| Drift detection | `monitoring/drift.py` (KS test) + Evidently report | Tested |
| Alerts (Prometheus + Grafana) | `monitoring/prometheus/alerts.yml`, `monitoring/grafana/` | Written (rules and dashboard syntax-checked) |
| Monitoring and performance report | `python -m monitoring.report` | Tested |
| Retraining procedure | [docs/deployment.md](docs/deployment.md) section 5 | Documented |

## Known limits
- No labels in production, so performance is monitored through proxies (confidence, detections per image) and input drift; accuracy is re-measured on the test split at each retraining.
- Alerts are visible in Prometheus and Grafana; no Alertmanager notifications (email, Slack) are configured.
- Drift triggers retraining only when enough new **labeled** images exist; otherwise it raises an alert.
- Production deployment is image promotion plus `scripts/deploy.py` on a Docker host; no cloud infrastructure is created.
- Spine OCR is hard: some books stay unidentified by design.
