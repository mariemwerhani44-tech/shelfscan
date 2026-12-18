import cv2
import numpy as np
import pytest
import yaml


@pytest.fixture
def make_dataset(tmp_path):
    """Create a tiny YOLO dataset with distinct random images and one label per image."""

    def _make(n_train=3, n_val=2, n_test=2):
        root = tmp_path / "raw"
        seed = 0
        for split, n in (("train", n_train), ("valid", n_val), ("test", n_test)):
            (root / split / "images").mkdir(parents=True)
            (root / split / "labels").mkdir(parents=True)
            for i in range(n):
                seed += 1
                img = np.random.default_rng(seed).integers(0, 255, (64, 64, 3), dtype=np.uint8)
                cv2.imwrite(str(root / split / "images" / f"{split}{i}.png"), img)
                (root / split / "labels" / f"{split}{i}.txt").write_text("0 0.5 0.5 0.2 0.8\n")
        cfg = {
            "path": str(root),
            "train": "train/images",
            "val": "valid/images",
            "test": "test/images",
            "names": {0: "book"},
        }
        (tmp_path / "data.yaml").write_text(yaml.safe_dump(cfg))
        return tmp_path / "data.yaml", root

    return _make
