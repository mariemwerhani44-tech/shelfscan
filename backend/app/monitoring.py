"""Structured prediction logs + Prometheus metrics."""

import json
import logging
import os
import time
from pathlib import Path

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

logger = logging.getLogger("shelfscan.monitoring")

REQUESTS = Counter("shelfscan_requests_total", "HTTP requests", ["endpoint", "status"])
REQUEST_SECONDS = Histogram(
    "shelfscan_request_seconds",
    "Total server time per request",
    buckets=(0.1, 0.25, 0.5, 1, 2, 5, 10, 30),
)
INFERENCE_SECONDS = Histogram(
    "shelfscan_inference_seconds",
    "Detection model time",
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)
DETECTIONS = Histogram(
    "shelfscan_detections_per_image",
    "Spines found per image",
    buckets=(0, 1, 5, 10, 20, 40, 80),
)
MEAN_CONFIDENCE = Histogram(
    "shelfscan_mean_confidence",
    "Mean detection confidence per image",
    buckets=(0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1),
)
MODEL_LOADED = Gauge("shelfscan_model_loaded", "1 if a model is loaded")
MODEL_INFO = Gauge("shelfscan_model_info", "Loaded model version", ["version"])
DRIFT_SHARE = Gauge("shelfscan_drift_share", "Share of drifted features in the last drift report")


def log_path() -> Path:
    return Path(os.getenv("PREDICTION_LOG", "/logs/predictions.jsonl"))


def drift_report_path() -> Path:
    return Path(os.getenv("DRIFT_REPORT", "/reports/drift.json"))


def _read_drift_share() -> float:
    try:
        return float(json.loads(drift_report_path().read_text()).get("share_drifted", 0.0))
    except (OSError, ValueError):
        return 0.0


DRIFT_SHARE.set_function(_read_drift_share)


def set_model(detector) -> None:
    MODEL_INFO.clear()
    if detector is None:
        MODEL_LOADED.set(0)
        return
    MODEL_LOADED.set(1)
    MODEL_INFO.labels(version=detector.version).set(1)


def log_event(event: str, **fields) -> None:
    """Append one JSON line. Logging must never break a request."""
    record = {"ts": time.time(), "event": event, **fields}
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError:
        logger.warning("could not write prediction log")
    logger.info(json.dumps(record))


def record_prediction(request_id, version, stats, dets, inference_ms, server_ms) -> None:
    confs = [d["confidence"] for d in dets]
    mean_conf = sum(confs) / len(confs) if confs else 0.0
    INFERENCE_SECONDS.observe(inference_ms / 1000)
    REQUEST_SECONDS.observe(server_ms / 1000)
    DETECTIONS.observe(len(dets))
    if dets:
        MEAN_CONFIDENCE.observe(mean_conf)
    log_event(
        "prediction",
        request_id=request_id,
        model_version=version,
        n_detections=len(dets),
        mean_confidence=round(mean_conf, 4),
        identified=sum(1 for d in dets if d.get("title")),
        inference_ms=round(inference_ms, 2),
        server_ms=round(server_ms, 2),
        **stats,
    )


def metrics_payload():
    return generate_latest(), CONTENT_TYPE_LATEST
