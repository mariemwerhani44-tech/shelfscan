"""Integration tests: real ONNX Runtime, real endpoints, payloads, latency, metrics and logs."""

import json

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import main
from app.inference import Detector
from helpers import make_dummy_onnx


def png_bytes(w=640, h=640):
    ok, buf = cv2.imencode(".png", np.full((h, w, 3), 90, np.uint8))
    return buf.tobytes()


@pytest.fixture
def client(tmp_path, monkeypatch):
    model = make_dummy_onnx(tmp_path / "best.onnx", [(320, 320, 100, 200, 0.9), (100, 300, 60, 180, 0.8)])
    monkeypatch.setenv("PREDICTION_LOG", str(tmp_path / "predictions.jsonl"))
    monkeypatch.setattr(main, "MODEL_PATH", model)
    monkeypatch.setattr(main, "META_PATH", str(tmp_path / "none.json"))
    with TestClient(main.app) as c:
        yield c, tmp_path


def test_model_loaded_from_real_onnx(client):
    c, _ = client
    body = c.get("/health").json()
    assert body["model_loaded"] is True
    assert "@" in body["model_version"]


def test_predict_payload_and_latency(client):
    c, _ = client
    r = c.post("/predict", files={"file": ("a.png", png_bytes(), "image/png")})
    body = r.json()
    assert r.status_code == 200
    assert body["count"] == 2
    d = body["detections"][0]
    assert set(d["box"]) == {"x1", "y1", "x2", "y2"} and 0 <= d["confidence"] <= 1
    assert body["inference_ms"] < 2000
    assert "X-Request-ID" in r.headers


def test_prediction_is_logged_as_json(client):
    c, tmp = client
    c.post("/predict", files={"file": ("a.png", png_bytes(), "image/png")})
    lines = (tmp / "predictions.jsonl").read_text().strip().splitlines()
    rec = json.loads(lines[-1])
    assert rec["event"] == "prediction" and rec["n_detections"] == 2
    assert {"brightness", "contrast", "sharpness", "inference_ms"} <= set(rec)


def test_errors_are_logged_and_counted(client):
    c, tmp = client
    r = c.post("/predict", files={"file": ("a.txt", b"nope", "text/plain")})
    assert r.status_code == 400
    assert '"event": "error"' in (tmp / "predictions.jsonl").read_text()
    assert 'shelfscan_requests_total{endpoint="/predict",status="400"}' in c.get("/metrics").text


def test_metrics_endpoint(client):
    c, _ = client
    c.post("/predict", files={"file": ("a.png", png_bytes(), "image/png")})
    text = c.get("/metrics").text
    assert "shelfscan_inference_seconds_bucket" in text and "shelfscan_model_loaded 1.0" in text


def test_reload_requires_token_and_keeps_old_model_on_failure(client, monkeypatch):
    c, _ = client
    assert c.post("/model/reload").status_code == 401
    ok = c.post("/model/reload", headers={"X-Admin-Token": "dev-token"})
    assert ok.status_code == 200
    before = c.get("/health").json()["model_version"]
    monkeypatch.setattr(main, "MODEL_PATH", "/does/not/exist.onnx")
    bad = c.post("/model/reload", headers={"X-Admin-Token": "dev-token"})
    assert bad.status_code == 500
    assert c.get("/health").json()["model_version"] == before


def test_detector_scales_boxes_back_to_original_image(tmp_path):
    model = make_dummy_onnx(tmp_path / "m.onnx", [(320, 320, 100, 200, 0.9)])
    det = Detector(model)
    dets, _ = det.predict(np.zeros((640, 1280, 3), np.uint8), conf=0.25, iou=0.35)
    b = dets[0]["box"]
    assert (round(b["x1"]), round(b["y1"]), round(b["x2"]), round(b["y2"])) == (
        540,
        120,
        740,
        520,
    )
