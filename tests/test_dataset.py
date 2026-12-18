import shutil

from src.data.dataset import check


def test_clean_dataset_passes(make_dataset):
    data_yaml, _ = make_dataset()
    assert check(str(data_yaml)) == 0


def test_leakage_between_splits_is_detected(make_dataset):
    data_yaml, root = make_dataset()
    shutil.copy(root / "train/images/train0.png", root / "test/images/leak.png")
    shutil.copy(root / "train/labels/train0.txt", root / "test/labels/leak.txt")
    assert check(str(data_yaml)) > 0


def test_missing_label_is_reported(make_dataset):
    data_yaml, root = make_dataset()
    (root / "train/labels/train1.txt").unlink()
    assert check(str(data_yaml)) > 0
