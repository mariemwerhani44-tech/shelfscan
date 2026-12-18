import shutil

from src.data.ingest import count_pending, ingest


def _add(inc, name, src_img, label=True):
    (inc / "images").mkdir(parents=True, exist_ok=True)
    (inc / "labels").mkdir(parents=True, exist_ok=True)
    shutil.copy(src_img, inc / "images" / name)
    if label:
        (inc / "labels" / (name.rsplit(".", 1)[0] + ".txt")).write_text("0 0.5 0.5 0.1 0.5\n")


def test_new_data_goes_to_train_only(make_dataset, tmp_path):
    _, raw = make_dataset()
    inc = tmp_path / "incoming"
    import cv2
    import numpy as np

    cv2.imwrite(str(tmp_path / "new.png"), np.random.default_rng(999).integers(0, 255, (64, 64, 3), dtype=np.uint8))
    _add(inc, "new.png", tmp_path / "new.png")
    assert count_pending(str(inc)) == 1
    stats = ingest(str(inc), str(raw))
    assert stats["added"] == 1
    assert (raw / "train/images/new.png").exists() and not (raw / "test/images/new.png").exists()
    assert count_pending(str(inc)) == 0


def test_duplicates_and_unlabeled_are_skipped(make_dataset, tmp_path):
    _, raw = make_dataset()
    inc = tmp_path / "incoming"
    _add(inc, "dup.png", raw / "train/images/train0.png")
    _add(inc, "nolabel.png", raw / "valid/images/valid0.png", label=False)
    stats = ingest(str(inc), str(raw))
    assert stats == {"added": 0, "skipped_duplicate": 1, "skipped_no_label": 1}
