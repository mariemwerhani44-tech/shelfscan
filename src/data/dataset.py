"""Dataset sanity checks: structure, empty labels and train/val/test leakage.

Usage: python -m src.data.dataset --data src/data/data.yaml
"""

import argparse
import hashlib
from pathlib import Path

import yaml

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def collect(split_dir: Path) -> dict:
    return {file_hash(p): p for p in split_dir.glob("*") if p.suffix.lower() in IMG_EXT}


def check(data_yaml: str) -> int:
    cfg = yaml.safe_load(Path(data_yaml).read_text())
    root = (Path(data_yaml).parent / cfg["path"]).resolve()
    splits = {s: collect(root / cfg[s]) for s in ("train", "val", "test") if s in cfg}
    problems = 0
    for name, items in splits.items():
        print(f"{name}: {len(items)} unique images")
        for p in items.values():
            label = p.parent.parent / "labels" / (p.stem + ".txt")
            if not label.exists():
                problems += 1
                print(f"  missing label: {p.name}")
    names = list(splits)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            leaked = set(splits[a]) & set(splits[b])
            if leaked:
                problems += len(leaked)
                print(f"DATA LEAKAGE: {len(leaked)} identical images in {a} and {b}")
    print("OK" if problems == 0 else f"{problems} problem(s) found")
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="src/data/data.yaml")
    raise SystemExit(1 if check(ap.parse_args().data) else 0)
