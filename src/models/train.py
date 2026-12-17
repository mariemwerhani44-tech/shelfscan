"""Train a YOLOv8 spine detector and track everything in MLflow.

Usage: python -m src.models.train --data src/data/data.yaml --model yolov8n.pt --run-name baseline
"""
import argparse
import shutil
from pathlib import Path

import mlflow
from ultralytics import YOLO


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="src/data/data.yaml")
    ap.add_argument("--model", default="yolov8n.pt", help="yolov8n.pt (baseline), yolov8s.pt / yolov8s-seg.pt (advanced)")
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--run-name", default="baseline")
    ap.add_argument("--tracking-uri", default="http://localhost:5000")
    ap.add_argument("--register-as", default="shelfscan-detector")
    args = ap.parse_args()

    mlflow.set_tracking_uri(args.tracking_uri)
    mlflow.set_experiment("shelfscan")

    with mlflow.start_run(run_name=args.run_name):
        mlflow.log_params(vars(args))
        model = YOLO(args.model)
        results = model.train(
            data=args.data, epochs=args.epochs, imgsz=args.imgsz, batch=args.batch,
            project="runs", name=args.run_name, exist_ok=True,
            mosaic=1.0, hsv_h=0.015, hsv_s=0.7, hsv_v=0.4, degrees=5.0, fliplr=0.0,
        )
        m = results.results_dict
        mlflow.log_metrics({
            "precision": m.get("metrics/precision(B)", 0.0),
            "recall": m.get("metrics/recall(B)", 0.0),
            "mAP50": m.get("metrics/mAP50(B)", 0.0),
            "mAP50_95": m.get("metrics/mAP50-95(B)", 0.0),
        })
        save_dir = Path(results.save_dir)
        best = save_dir / "weights" / "best.pt"
        for artifact in (save_dir / "results.csv", save_dir / "results.png", save_dir / "confusion_matrix.png"):
            if artifact.exists():
                mlflow.log_artifact(str(artifact))
        mlflow.log_artifact(str(best), artifact_path="weights")
        Path("models").mkdir(exist_ok=True)
        shutil.copy(best, f"models/{args.run_name}.pt")
        # Register in the Model Registry (promote to Staging/Production from the MLflow UI)
        run_id = mlflow.active_run().info.run_id
        mlflow.register_model(f"runs:/{run_id}/weights", args.register_as)


if __name__ == "__main__":
    main()
