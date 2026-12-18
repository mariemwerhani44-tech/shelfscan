"""Generate the monitoring and performance report (Markdown) from prediction logs.

Usage: python -m monitoring.report --log logs/predictions.jsonl --reference monitoring/reference.csv
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from monitoring.drift import detect_drift, load_window


def build_report(log_path: str, reference_csv: str, params: dict) -> str:
    mon = params.get("monitoring", {})
    events = []
    p = Path(log_path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    preds = pd.DataFrame([e for e in events if e.get("event") == "prediction"])
    errors = [e for e in events if e.get("event") == "error"]
    lines = [
        "# ShelfScan monitoring report",
        f"Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
    ]
    total = len(preds) + len(errors)
    lines += ["## Service health", f"- Predictions logged: **{len(preds)}**", f"- Errors logged: **{len(errors)}**"]
    lines.append(f"- Error rate: **{(len(errors) / total * 100) if total else 0:.1f}%**")
    if len(preds):
        q = preds["server_ms"].quantile([0.5, 0.95, 0.99])
        lines += [
            "",
            "## Latency",
            f"- Server time p50 / p95 / p99: **{q[0.5]:.0f} / {q[0.95]:.0f} / {q[0.99]:.0f} ms**",
            f"- Model time (mean): **{preds['inference_ms'].mean():.1f} ms**",
            "",
            "## Model behaviour (proxy for performance, no labels in production)",
            f"- Detections per image (mean): **{preds['n_detections'].mean():.1f}**",
            f"- Mean detection confidence: **{preds['mean_confidence'].mean():.2f}** (alert below {mon.get('min_mean_confidence', 0.4)})",
        ]
        if "identified" in preds:
            ratio = preds["identified"].sum() / max(1, preds["n_detections"].sum())
            lines.append(f"- Share of spines identified as a book: **{ratio * 100:.0f}%**")
    ref_path = Path(reference_csv)
    lines += ["", "## Data drift"]
    if ref_path.exists() and len(preds):
        res = detect_drift(
            pd.read_csv(ref_path),
            load_window(log_path, mon.get("window", 500)),
            mon.get("min_samples", 30),
            mon.get("p_value", 0.05),
            mon.get("drift_share_threshold", 0.3),
        )
        lines.append(
            f"- Status: **{res['status']}**, drifted features: **{res['share_drifted'] * 100:.0f}%**, drift detected: **{res['drift_detected']}**"
        )
        if res["features"]:
            lines += ["", "| Feature | KS statistic | p-value | Drifted |", "|---|---|---|---|"]
            lines += [
                f"| {k} | {v['statistic']} | {v['p_value']} | {v['drifted']} |" for k, v in res["features"].items()
            ]
    else:
        lines.append("- Not available yet (needs `monitoring/reference.csv` and logged predictions).")
    lines += [
        "",
        "## Retraining procedure",
        "1. Label recent production images and put them in `data/incoming/`.",
        "2. Run the Prefect flow `retrain-model` (or wait for the weekly schedule).",
        "3. The candidate is promoted only if it passes the quality gate in `params.yaml`; otherwise the production model is kept.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    from src.utils.params import load_params

    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default="logs/predictions.jsonl")
    ap.add_argument("--reference", default="monitoring/reference.csv")
    ap.add_argument("--out", default="docs/monitoring_report.md")
    a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(build_report(a.log, a.reference, load_params()), encoding="utf-8")
    print("report written to", a.out)
