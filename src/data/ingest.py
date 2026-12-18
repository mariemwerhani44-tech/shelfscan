"""Ingest new labeled images into the TRAIN split only (never val/test, to avoid leakage).

Drop pairs into data/incoming/images/x.jpg + data/incoming/labels/x.txt, then run:
    python -m src.data.ingest
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}
SPLIT_DIRS = ("train", "valid", "val", "test")


def _hash(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def existing_hashes(raw_dir: Path) -> set:
    out = set()
    for split in SPLIT_DIRS:
        d = raw_dir / split / "images"
        if d.is_dir():
            out |= {_hash(p) for p in d.iterdir() if p.suffix.lower() in IMG_EXT}
    return out


def _pairs(incoming: Path):
    img_dir = incoming / "images"
    if not img_dir.is_dir():
        return []
    return [p for p in sorted(img_dir.iterdir()) if p.suffix.lower() in IMG_EXT]


def count_pending(incoming_dir: str = "data/incoming") -> int:
    inc = Path(incoming_dir)
    return sum(1 for p in _pairs(inc) if (inc / "labels" / f"{p.stem}.txt").exists())


def ingest(incoming_dir: str = "data/incoming", raw_dir: str = "data/raw") -> dict:
    inc, raw = Path(incoming_dir), Path(raw_dir)
    seen = existing_hashes(raw)
    out_img, out_lbl = raw / "train" / "images", raw / "train" / "labels"
    out_img.mkdir(parents=True, exist_ok=True)
    out_lbl.mkdir(parents=True, exist_ok=True)
    done = inc / "_ingested"
    done.mkdir(parents=True, exist_ok=True)
    stats = {"added": 0, "skipped_duplicate": 0, "skipped_no_label": 0}
    for img in _pairs(inc):
        label = inc / "labels" / f"{img.stem}.txt"
        if not label.exists():
            stats["skipped_no_label"] += 1
            continue
        h = _hash(img)
        if h in seen:
            stats["skipped_duplicate"] += 1
            shutil.move(str(img), str(done / img.name))
            shutil.move(str(label), str(done / label.name))
            continue
        seen.add(h)
        shutil.copy(img, out_img / img.name)
        shutil.copy(label, out_lbl / label.name)
        shutil.move(str(img), str(done / img.name))
        shutil.move(str(label), str(done / label.name))
        stats["added"] += 1
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--incoming", default="data/incoming")
    ap.add_argument("--raw", default="data/raw")
    a = ap.parse_args()
    print(json.dumps(ingest(a.incoming, a.raw)))
