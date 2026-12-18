from orchestration import logic


def test_gate_rejects_below_minimum():
    ok, _ = logic.passes_gate(0.10, None, min_abs=0.2)
    assert not ok


def test_gate_accepts_first_model():
    assert logic.passes_gate(0.5, None, min_abs=0.2)[0]


def test_gate_requires_beating_production():
    assert not logic.passes_gate(0.50, 0.55, 0.2, 0.0)[0]
    assert logic.passes_gate(0.56, 0.55, 0.2, 0.0)[0]
    assert not logic.passes_gate(0.56, 0.55, 0.2, 0.05)[0]


def test_retrain_needs_labeled_data():
    assert logic.should_retrain(60, 50, False, False)["retrain"]
    d = logic.should_retrain(5, 50, True, False)
    assert not d["retrain"] and d["alert"] and "label" in d["reason"]
    assert logic.should_retrain(0, 50, False, False) == {"retrain": False, "alert": False, "reason": "no trigger"}


def test_backup_install_and_restore(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    (models / "best.onnx").write_bytes(b"old")
    (models / "metadata.json").write_text("old")
    assert logic.backup_model(str(models)) is not None
    cand = tmp_path / "cand"
    cand.mkdir()
    (cand / "best.onnx").write_bytes(b"new")
    logic.install_candidate(str(cand), str(models))
    assert (models / "best.onnx").read_bytes() == b"new"
    assert logic.restore_latest_backup(str(models))
    assert (models / "best.onnx").read_bytes() == b"old"


def test_restore_without_backup_returns_false(tmp_path):
    assert logic.restore_latest_backup(str(tmp_path)) is False
