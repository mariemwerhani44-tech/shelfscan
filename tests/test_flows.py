"""Run the real Prefect flows in an ephemeral Prefect server."""

import json

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("prefect")
from prefect.testing.utilities import prefect_test_harness  # noqa: E402

from monitoring.drift import FEATURES  # noqa: E402
from orchestration import flows  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def harness():
    with prefect_test_harness():
        yield


def _log(path, brightness, n=60):
    r = np.random.default_rng(0)
    rows = [
        {
            "event": "prediction",
            "brightness": float(r.normal(brightness, 5)),
            "contrast": float(r.normal(50, 3)),
            "sharpness": float(r.normal(300, 20)),
            "width": 1000,
            "height": 800,
            "n_detections": int(r.poisson(15)),
            "mean_confidence": float(r.normal(0.7, 0.03)),
        }
        for _ in range(n)
    ]
    path.write_text("\n".join(json.dumps(x) for x in rows))


def test_monitor_flow_detects_drift_and_alerts(tmp_path, monkeypatch):
    ref = pd.DataFrame(
        {f: np.random.default_rng(1).normal(v, 1, 200) for f, v in zip(FEATURES, [120, 50, 300, 1000, 800, 15, 0.7])}
    )
    ref.to_csv(tmp_path / "ref.csv", index=False)
    _log(tmp_path / "p.jsonl", brightness=40)
    for k, v in {
        "PREDICTION_LOG": tmp_path / "p.jsonl",
        "REFERENCE_CSV": tmp_path / "ref.csv",
        "REPORT_DIR": tmp_path / "rep",
        "INCOMING_DIR": tmp_path / "inc",
    }.items():
        monkeypatch.setenv(k, str(v))
    out = flows.monitor_flow(trigger_retrain=True)
    assert out["drift"]["drift_detected"]
    assert out["decision"]["alert"] and not out["decision"]["retrain"]  # no labeled data pending
    assert (tmp_path / "rep" / "drift.json").exists()


def test_ingest_flow(make_dataset, tmp_path, monkeypatch):
    _, raw = make_dataset()
    monkeypatch.setenv("RAW_DIR", str(raw))
    monkeypatch.setenv("INCOMING_DIR", str(tmp_path / "empty"))
    assert flows.ingest_flow()["added"] == 0
