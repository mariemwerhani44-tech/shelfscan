import json

import numpy as np
import pandas as pd

from monitoring.drift import FEATURES, detect_drift, load_window, write_reports


def frame(n, brightness, seed):
    r = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "brightness": r.normal(brightness, 10, n),
            "contrast": r.normal(50, 5, n),
            "sharpness": r.normal(300, 40, n),
            "width": 1000,
            "height": 800,
            "n_detections": r.poisson(15, n),
            "mean_confidence": r.normal(0.7, 0.05, n),
        }
    )


def test_same_distribution_no_drift():
    res = detect_drift(frame(300, 120, 1), frame(300, 120, 2))
    assert res["status"] == "ok" and not res["drift_detected"]


def test_dark_images_cause_drift():
    cur = frame(300, 60, 3)
    cur["contrast"] = cur["contrast"] * 0.4
    cur["sharpness"] = cur["sharpness"] * 0.3
    res = detect_drift(frame(300, 120, 1), cur)
    assert res["drift_detected"] and res["features"]["brightness"]["drifted"]


def test_too_few_samples_is_not_an_alarm():
    res = detect_drift(frame(300, 120, 1), frame(5, 20, 2))
    assert res["status"] == "insufficient_data" and not res["drift_detected"]


def test_load_window_and_reports(tmp_path):
    log = tmp_path / "p.jsonl"
    rows = [{"event": "prediction", **{f: float(i) for f in FEATURES}} for i in range(40)] + [{"event": "error"}, "bad"]
    log.write_text("\n".join(json.dumps(r) for r in rows[:-1]) + "\nnot json\n")
    cur = load_window(str(log), n=30)
    assert len(cur) == 30
    res = detect_drift(frame(100, 120, 1), cur)
    write_reports(res, frame(100, 120, 1), cur, str(tmp_path / "out"))
    assert json.loads((tmp_path / "out" / "drift.json").read_text())["status"] == res["status"]


def test_monitoring_report_contains_all_sections(tmp_path):
    from monitoring.report import build_report

    log = tmp_path / "p.jsonl"
    rows = [
        {
            "event": "prediction",
            "server_ms": 300 + i,
            "inference_ms": 50,
            "n_detections": 12,
            "mean_confidence": 0.7,
            "identified": 3,
            "brightness": 100.0 + i % 5,
            "contrast": 50.0,
            "sharpness": 300.0,
            "width": 1000,
            "height": 800,
        }
        for i in range(60)
    ] + [{"event": "error", "status": 400}]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    frame(100, 100, 1).to_csv(tmp_path / "ref.csv", index=False)
    text = build_report(str(log), str(tmp_path / "ref.csv"), {"monitoring": {}})
    for section in (
        "## Service health",
        "## Latency",
        "## Model behaviour",
        "## Data drift",
        "## Retraining procedure",
    ):
        assert section in text
    assert "Error rate" in text and "p50 / p95 / p99" in text
