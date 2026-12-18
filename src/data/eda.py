"""Exploratory data analysis of a YOLO dataset: boxes per image, box sizes, aspect ratios.

Usage: python -m src.data.eda --data src/data/data.yaml --out reports/eda
"""

import argparse
from pathlib import Path

import pandas as pd
import yaml


def load_boxes(data_yaml: str) -> pd.DataFrame:
    cfg = yaml.safe_load(Path(data_yaml).read_text())
    root = (Path(data_yaml).parent / cfg["path"]).resolve()
    rows = []
    for split in ("train", "val", "test"):
        if split not in cfg:
            continue
        images = root / cfg[split]
        labels = images.parent / "labels"
        for img in sorted(images.glob("*")):
            lbl = labels / f"{img.stem}.txt"
            lines = lbl.read_text().split("\n") if lbl.exists() else []
            boxes = [ln.split() for ln in lines if ln.strip()]
            if not boxes:
                rows.append({"split": split, "image": img.name, "cls": None, "w": None, "h": None})
            for b in boxes:
                rows.append({"split": split, "image": img.name, "cls": int(b[0]), "w": float(b[3]), "h": float(b[4])})
    df = pd.DataFrame(rows)
    df["aspect"] = df["h"] / df["w"]
    return df


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    per_image = df.groupby(["split", "image"])["cls"].count().rename("boxes").reset_index()
    return per_image.groupby("split").agg(
        images=("image", "count"),
        boxes=("boxes", "sum"),
        boxes_per_image=("boxes", "mean"),
        empty_images=("boxes", lambda s: int((s == 0).sum())),
    )


def plot(df: pd.DataFrame, out_dir: str) -> list:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    per_image = df.groupby(["split", "image"])["cls"].count().rename("boxes").reset_index()
    for name, data, label in [
        ("boxes_per_image", per_image["boxes"], "Spines per image"),
        ("box_height", df["h"].dropna(), "Box height (fraction of image)"),
        ("aspect_ratio", df["aspect"].dropna().clip(upper=15), "Height / width of a box"),
    ]:
        fig, ax = plt.subplots(figsize=(6, 3.5))
        ax.hist(data, bins=30, color="#0f6e68")
        ax.set_xlabel(label)
        ax.set_ylabel("count")
        fig.tight_layout()
        path = out / f"{name}.png"
        fig.savefig(path, dpi=120)
        plt.close(fig)
        files.append(str(path))
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="src/data/data.yaml")
    ap.add_argument("--out", default="reports/eda")
    a = ap.parse_args()
    d = load_boxes(a.data)
    print(summarize(d))
    print(plot(d, a.out))
