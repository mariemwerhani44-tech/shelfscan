# Architecture

```mermaid
flowchart LR
  subgraph Data["Data (DVC)"]
    RAW[("data/raw")] --- REMOTE[("DVC remote")]
    INC["data/incoming<br/>new labeled images"]
  end
  subgraph Train["Training"]
    PARAMS["params.yaml"] --> TRAIN["src.models.train<br/>YOLOv8 n / s"]
    RAW --> TRAIN
    TRAIN --> MLF[("MLflow<br/>runs + Model Registry")]
    TRAIN --> EVAL["src.models.evaluate<br/>ONNX export"]
  end
  subgraph Orchestration["Prefect (UI :4200)"]
    ING["ingest-new-data<br/>hourly"] --> INC
    RET["retrain-model<br/>weekly / on demand"]
    MON["monitor-model<br/>hourly"]
  end
  subgraph Serving["Serving"]
    EVAL -->|"quality gate, then copy + reload"| API["FastAPI + ONNX Runtime<br/>:8000"]
    UI["React / nginx<br/>:3000"] --> API
  end
  subgraph Monitoring["Monitoring"]
    API -->|"/metrics"| PROM["Prometheus :9090<br/>alert rules"]
    PROM --> GRAF["Grafana :3001"]
    API -->|"JSON logs"| LOGS[("logs/predictions.jsonl")]
    LOGS --> MON
    MON -->|"drift.json, Evidently HTML"| API
  end
  RET --> TRAIN
  MON -->|"drift + labeled data"| RET
  CI["GitHub Actions<br/>CI / CD / CT"] -->|"build, smoke test, promote"| GHCR[("GHCR images")]
  CI -->|"CT trigger"| RET
```

## Components

| Part | Technology | Role |
|---|---|---|
| Data versioning | DVC | `data/raw` and weights live in a DVC remote, Git keeps pointers |
| Pipeline | `dvc.yaml` + `params.yaml` | prepare, train, evaluate; re-runs when a parameter or dependency changes |
| Tracking | MLflow | parameters, metrics, curves, git commit and data hash of every run |
| Registry | MLflow Model Registry | versions with `staging` and `production` aliases; metric stored for the quality gate |
| Orchestration | Prefect | ingestion, retraining and monitoring flows with retries, schedules and failure hooks |
| Serving | FastAPI + ONNX Runtime | `/predict`, `/health`, `/metrics`, `/model/reload` |
| Monitoring | Prometheus, Grafana, Evidently | latency, errors, confidence, drift, alerts |
| CI/CD/CT | GitHub Actions + GHCR | lint and tests, image build, staging smoke test, production promotion, rollback, retraining trigger |

## Retraining decision (Continuous Training)

1. `monitor-model` compares the last predictions with the reference (validation set behaviour).
2. If drift or low confidence is found **and** at least `min_new_images` labeled images wait in `data/incoming/`, `retrain-model` starts. With no labeled data it raises an alert only, because retraining on the same data cannot fix drift.
3. `retrain-model` ingests the new data into the **train split only**, trains, evaluates on the test split, then applies the **quality gate** (absolute minimum and no worse than the production model).
4. A passing candidate gets the `staging` alias, its ONNX file is backed up and installed, and the API reloads it. If the reload fails, the previous model is restored (rollback).
5. Promotion to `production` is manual by default (`auto_promote_production` parameter).
