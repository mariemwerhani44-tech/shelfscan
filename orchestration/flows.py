"""Prefect flows: ingestion, retraining (Continuous Training) and monitoring.

Run `python -m orchestration.serve` to register the schedules, then open the Prefect UI (port 4200).
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pandas as pd
from prefect import flow, get_run_logger, task

from monitoring import drift
from orchestration import logic
from src.data import ingest
from src.models import registry
from src.utils.params import load_params


def env(name: str, default: str) -> str:
    return os.getenv(name, default)


def notify_failure(flow_obj, flow_run, state):
    """Failure hook: record the failure where Prometheus/Grafana dashboards and the report can find it."""
    out = Path(env("REPORT_DIR", "monitoring/reports"))
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "failures.jsonl", "a", encoding="utf-8") as f:
        f.write(
            json.dumps({"ts": time.time(), "flow": flow_obj.name, "run": flow_run.name, "state": state.name}) + "\n"
        )


@task(retries=1, retry_delay_seconds=10)
def run_step(cmd: list, name: str) -> str:
    log = get_run_logger()
    log.info("%s: %s", name, " ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        log.error("%s failed:\n%s", name, proc.stderr[-2000:])
        raise RuntimeError(f"step '{name}' failed with code {proc.returncode}")
    return proc.stdout[-2000:]


@task
def ingest_task() -> dict:
    return ingest.ingest(env("INCOMING_DIR", "data/incoming"), env("RAW_DIR", "data/raw"))


@task(retries=2, retry_delay_seconds=5)
def reload_backend() -> dict:
    r = httpx.post(
        env("BACKEND_URL", "http://localhost:8000") + "/model/reload",
        headers={"X-Admin-Token": env("ADMIN_TOKEN", "dev-token")},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


@task
def deploy_candidate(candidate_dir: str, models_dir: str) -> dict:
    """Install the new model and reload the API. If anything fails, roll back to the previous model."""
    log = get_run_logger()
    backup = logic.backup_model(models_dir)
    logic.install_candidate(candidate_dir, models_dir)
    try:
        return reload_backend.fn()
    except Exception:
        log.error("Deployment failed, rolling back to %s", backup)
        if logic.restore_latest_backup(models_dir):
            try:
                reload_backend.fn()
            except Exception:  # noqa: BLE001
                log.error("Reload after rollback failed too: restart the backend container")
        raise


@flow(name="ingest-new-data", on_failure=[notify_failure])
def ingest_flow() -> dict:
    stats = ingest_task()
    get_run_logger().info("ingestion: %s", stats)
    return stats


@flow(name="retrain-model", on_failure=[notify_failure])
def retrain_flow(reason: str = "manual", auto_promote_production: bool = False) -> dict:
    log = get_run_logger()
    params = load_params()
    uri = env("MLFLOW_TRACKING_URI", "http://localhost:5000")
    models_dir = env("MODELS_DIR", "models")
    log.info("retraining started (%s)", reason)
    stats = ingest_task()
    run_step(["python", "-m", "src.data.dataset", "--data", params["data"]["config"]], "validate-data")
    run_step([sys.executable, "-m", "src.models.train", "--tracking-uri", uri], "train")
    cand_dir = str(Path(models_dir) / "candidate_out")
    run_step(
        [
            sys.executable,
            "-m",
            "src.models.evaluate",
            "--weights",
            f"{models_dir}/candidate.pt",
            "--out",
            cand_dir,
            "--tracking-uri",
            uri,
        ],
        "evaluate",
    )
    meta = json.loads((Path(cand_dir) / "metadata.json").read_text())
    gate = params["quality_gate"]
    metric = meta["metrics"][gate["metric"]]
    name = params["train"]["register_as"]
    version = registry.latest_version(name)
    ok, why = logic.passes_gate(
        metric, registry.alias_metric(name, "production"), gate["min_abs"], gate["min_improvement"]
    )
    if not ok:
        log.warning("candidate v%s rejected: %s", version, why)
        return {"promoted": False, "version": version, "reason": why, "ingestion": stats}
    registry.promote(name, version, "staging", metric)
    deployed = deploy_candidate(cand_dir, models_dir)
    if auto_promote_production:
        registry.promote(name, version, "production", metric)
    log.info("candidate v%s accepted: %s", version, why)
    return {"promoted": True, "version": version, "reason": why, "deployed": deployed, "ingestion": stats}


@flow(name="monitor-model", on_failure=[notify_failure])
def monitor_flow(trigger_retrain: bool = True) -> dict:
    log = get_run_logger()
    mon = load_params().get("monitoring", {})
    report_dir = env("REPORT_DIR", "monitoring/reports")
    cur = drift.load_window(env("PREDICTION_LOG", "logs/predictions.jsonl"), mon.get("window", 500))
    ref_path = Path(env("REFERENCE_CSV", "monitoring/reference.csv"))
    ref = pd.read_csv(ref_path) if ref_path.exists() else pd.DataFrame()
    result = drift.detect_drift(
        ref, cur, mon.get("min_samples", 30), mon.get("p_value", 0.05), mon.get("drift_share_threshold", 0.3)
    )
    drift.write_reports(result, ref, cur, report_dir)
    low_conf = bool(
        len(cur) and "mean_confidence" in cur and cur["mean_confidence"].mean() < mon.get("min_mean_confidence", 0.4)
    )
    pending = ingest.count_pending(env("INCOMING_DIR", "data/incoming"))
    decision = logic.should_retrain(
        pending, load_params()["continuous_training"]["min_new_images"], result["drift_detected"], low_conf
    )
    log.info(
        "monitoring: status=%s drift=%s low_conf=%s -> %s",
        result["status"],
        result["drift_detected"],
        low_conf,
        decision["reason"],
    )
    if decision["alert"]:
        log.warning("ALERT: %s", decision["reason"])
    if decision["retrain"] and trigger_retrain:
        retrain_flow(reason=decision["reason"])
    return {"drift": result, "decision": decision}
