"""Train a YOLOv8 spine detector and track everything in MLflow.

Defaults come from params.yaml; any command-line flag overrides them.
Usage: python -m src.models.train --model yolov8s.pt --run-name advanced --epochs 80
"""

import argparse
import os
import shutil
import subprocess
from pathlib import Path

import mlflow
import yaml
from ultralytics import YOLO

from src.utils.params import load_params


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def data_version(path: str = "data/raw.dvc") -> str:
    try:
        return yaml.safe_load(Path(path).read_text())["outs"][0]["md5"]
    except Exception:  # noqa: BLE001
        return "unknown"


def main():
    params = load_params()
    t, aug = params.get("train", {}), params.get("augment", {})
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=params.get("data", {}).get("config", "src/data/data.yaml"))
    ap.add_argument(
        "--model", default=t.get("model", "yolov8n.pt"), help="yolov8n.pt (baseline), yolov8s.pt (advanced)"
    )
    ap.add_argument("--epochs", type=int, default=t.get("epochs", 50))
    ap.add_argument("--imgsz", type=int, default=t.get("imgsz", 640))
    ap.add_argument("--batch", type=int, default=t.get("batch", 16))
    ap.add_argument("--run-name", default=t.get("run_name", "candidate"))
    ap.add_argument("--tracking-uri", default=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    ap.add_argument("--register-as", default=t.get("register_as", "shelfscan-detector"))
    args = ap.parse_args()

    # Ultralytics has its own MLflow callback (per-epoch curves). These variables make it log
    # into the same server and experiment as this script instead of a separate local folder.
    os.environ["MLFLOW_TRACKING_URI"] = args.tracking_uri
    os.environ["MLFLOW_EXPERIMENT_NAME"] = "shelfscan"
    mlflow.set_tracking_uri(args.tracking_uri)
    mlflow.set_experiment("shelfscan")

    with mlflow.start_run(run_name=args.run_name):
        mlflow.log_params(vars(args))
        mlflow.log_params({f"aug_{k}": v for k, v in aug.items()})
        # Traceability: which code and which data produced this run
        mlflow.set_tags({"git_commit": git_commit(), "data_version_md5": data_version()})
        model = YOLO(args.model)
        results = model.train(
            data=args.data,
            epochs=args.epochs,
            imgsz=args.imgsz,
            batch=args.batch,
            project="runs",
            name=args.run_name,
            exist_ok=True,
            **aug,
        )
        m = results.results_dict
        mlflow.log_metrics(
            {
                "precision": m.get("metrics/precision(B)", 0.0),
                "recall": m.get("metrics/recall(B)", 0.0),
                "mAP50": m.get("metrics/mAP50(B)", 0.0),
                "mAP50_95": m.get("metrics/mAP50-95(B)", 0.0),
            }
        )
        save_dir = Path(results.save_dir)
        best = save_dir / "weights" / "best.pt"
        for artifact in (save_dir / "results.csv", save_dir / "results.png", save_dir / "confusion_matrix.png"):
            if artifact.exists():
                mlflow.log_artifact(str(artifact))
        mlflow.log_artifact(str(best), artifact_path="weights")
        Path("models").mkdir(exist_ok=True)
        shutil.copy(best, f"models/{args.run_name}.pt")
        run_id = mlflow.active_run().info.run_id
        try:  # promote to Staging/Production afterwards (src/models/registry.py)
            mlflow.register_model(f"runs:/{run_id}/weights", args.register_as)
        except Exception as e:  # noqa: BLE001
            print("Model Registry step skipped:", e)


if __name__ == "__main__":
    main()
