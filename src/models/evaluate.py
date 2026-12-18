"""Evaluate weights, export to ONNX (FP32 + FP16), benchmark latency, write metadata.json.

Usage: python -m src.models.evaluate --weights models/baseline.pt --data src/data/data.yaml --out models
"""

import argparse
import json
import os
import time
from pathlib import Path

import mlflow
import numpy as np
import onnxruntime as ort
from ultralytics import YOLO

from src.utils.params import load_params


def bench_onnx(path: str, imgsz: int, runs: int = 30) -> float:
    sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    inp = sess.get_inputs()[0]
    dtype = np.float16 if "float16" in inp.type else np.float32
    x = np.random.rand(1, 3, imgsz, imgsz).astype(dtype)
    for _ in range(5):
        sess.run(None, {inp.name: x})
    t = time.perf_counter()
    for _ in range(runs):
        sess.run(None, {inp.name: x})
    return (time.perf_counter() - t) / runs * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--data", default="src/data/data.yaml")
    ap.add_argument("--out", default="models")
    ap.add_argument("--imgsz", type=int, default=load_params().get("evaluate", {}).get("imgsz", 640))
    ap.add_argument("--tracking-uri", default=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    model = YOLO(args.weights)
    val = model.val(data=args.data, imgsz=args.imgsz, split="test")

    fp32 = Path(model.export(format="onnx", imgsz=args.imgsz, opset=17, simplify=True))
    (out / "best.onnx").write_bytes(fp32.read_bytes())
    latency = {"onnx_fp32_cpu_ms": round(bench_onnx(str(out / "best.onnx"), args.imgsz), 2)}
    try:  # FP16 export needs a GPU; skipped silently otherwise
        fp16 = Path(YOLO(args.weights).export(format="onnx", imgsz=args.imgsz, half=True, device=0))
        (out / "best_fp16.onnx").write_bytes(fp16.read_bytes())
        latency["onnx_fp16_ms"] = round(bench_onnx(str(out / "best_fp16.onnx"), args.imgsz), 2)
    except Exception as e:  # noqa: BLE001
        print("FP16 export skipped:", e)

    metadata = {
        "name": "shelfscan-detector",
        "architecture": Path(args.weights).stem,
        "input_size": args.imgsz,
        "classes": list(model.names.values()),
        "metrics": {
            "precision": float(val.box.mp),
            "recall": float(val.box.mr),
            "mAP50": float(val.box.map50),
            "mAP50_95": float(val.box.map),
        },
        "latency": latency,
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2))
    mlflow.set_tracking_uri(args.tracking_uri)
    mlflow.set_experiment("shelfscan")
    with mlflow.start_run(run_name=f"eval-{Path(args.weights).stem}"):
        mlflow.log_metrics({**metadata["metrics"], **latency})
        mlflow.log_artifact(str(out / "metadata.json"))
        mlflow.log_artifact(str(out / "best.onnx"))
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
