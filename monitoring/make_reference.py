"""Build the reference dataset: how the model behaves on validation images.

Usage: python -m monitoring.make_reference --images data/raw/valid/images --model models/best.onnx
"""

import argparse
import sys
from pathlib import Path

import cv2
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.features import image_stats  # noqa: E402
from app.inference import Detector  # noqa: E402


def build(images_dir: str, model: str = None, meta: str = None) -> pd.DataFrame:
    det = Detector(model, meta) if model and Path(model).exists() else None
    rows = []
    for p in sorted(Path(images_dir).glob("*")):
        img = cv2.imread(str(p))
        if img is None:
            continue
        row = image_stats(img)
        if det:
            dets, _ = det.predict(img, 0.25, 0.35)
            row["n_detections"] = len(dets)
            row["mean_confidence"] = sum(d["confidence"] for d in dets) / len(dets) if dets else 0.0
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default="data/raw/valid/images")
    ap.add_argument("--model", default="models/best.onnx")
    ap.add_argument("--meta", default="models/metadata.json")
    ap.add_argument("--out", default="monitoring/reference.csv")
    a = ap.parse_args()
    df = build(a.images, a.model, a.meta)
    df.to_csv(a.out, index=False)
    print(f"{len(df)} reference rows -> {a.out}")
