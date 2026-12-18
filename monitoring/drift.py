"""Data drift detection on production prediction logs.

The decision uses a two-sample Kolmogorov-Smirnov test per feature (light, testable);
an Evidently HTML report is generated in addition when Evidently is installed.
Production has no ground-truth labels, so we monitor inputs (image statistics) and
model behaviour (number of detections, confidence) as proxies for performance.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from scipy.stats import ks_2samp

FEATURES = ["brightness", "contrast", "sharpness", "width", "height", "n_detections", "mean_confidence"]


def load_window(log_path: str, n: int = 500) -> pd.DataFrame:
    path = Path(log_path)
    if not path.exists():
        return pd.DataFrame(columns=FEATURES)
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("event") == "prediction":
            rows.append(rec)
    return pd.DataFrame(rows[-n:]) if rows else pd.DataFrame(columns=FEATURES)


def detect_drift(reference, current, min_samples=30, p_value=0.05, share_threshold=0.3) -> dict:
    feats = [f for f in FEATURES if f in reference.columns and f in current.columns]
    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "n_reference": int(len(reference)),
        "n_current": int(len(current)),
        "share_drifted": 0.0,
        "drift_detected": False,
        "features": {},
    }
    if len(current) < min_samples or not feats:
        result["status"] = "insufficient_data"
        return result
    for f in feats:
        stat, p = ks_2samp(reference[f].dropna(), current[f].dropna())
        result["features"][f] = {
            "statistic": round(float(stat), 4),
            "p_value": round(float(p), 6),
            "drifted": bool(p < p_value),
        }
    result["share_drifted"] = round(sum(v["drifted"] for v in result["features"].values()) / len(feats), 4)
    result["drift_detected"] = result["share_drifted"] >= share_threshold
    result["status"] = "ok"
    return result


def write_reports(result: dict, reference, current, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "drift.json").write_text(json.dumps(result, indent=2))
    feats = list(result["features"])
    if not feats:
        return
    try:
        from evidently.metric_preset import DataDriftPreset
        from evidently.report import Report

        report = Report(metrics=[DataDriftPreset()])
        report.run(reference_data=reference[feats], current_data=current[feats])
        report.save_html(str(out / "drift_report.html"))
    except Exception as exc:  # noqa: BLE001  (Evidently is optional)
        (out / "drift_report.txt").write_text(f"Evidently report skipped: {exc}")
