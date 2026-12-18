import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app


class FakeDetector:
    version = "fake.onnx"
    size = 640
    classes = ["book"]
    metadata = {"name": "fake", "architecture": "yolov8n", "metrics": {"mAP50": 0.9}}

    def predict(self, img, conf=0.25, iou=0.45):
        return [
            {
                "id": 0,
                "class_id": 0,
                "label": "book",
                "confidence": 0.9,
                "box": {"x1": 5.0, "y1": 5.0, "x2": 50.0, "y2": 90.0},
                "text": None,
            }
        ], 3.0


def png_bytes(w=100, h=100):
    ok, buf = cv2.imencode(".png", np.zeros((h, w, 3), np.uint8))
    return buf.tobytes()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def loaded_client(client):
    app.state.detector = FakeDetector()
    yield client
    app.state.detector = None


def test_health_without_model(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["model_loaded"] is False


def test_predict_503_without_model(client):
    r = client.post("/predict", files={"file": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 503


def test_metadata(loaded_client):
    r = loaded_client.get("/model/metadata")
    assert r.status_code == 200
    assert r.json()["classes"] == ["book"]


def test_predict_ok(loaded_client):
<<<<<<< HEAD
    r = loaded_client.post("/predict", files={"file": ("a.png", png_bytes(), "image/png")})
=======
    r = loaded_client.post(
        "/predict", files={"file": ("a.png", png_bytes(), "image/png")}
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
    body = r.json()
    assert r.status_code == 200
    assert body["count"] == 1 and body["image_width"] == 100


def test_predict_rejects_non_image(loaded_client):
<<<<<<< HEAD
    r = loaded_client.post("/predict", files={"file": ("a.txt", b"hello", "text/plain")})
=======
    r = loaded_client.post(
        "/predict", files={"file": ("a.txt", b"hello", "text/plain")}
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
    assert r.status_code == 400


def test_visualize_returns_png(loaded_client):
<<<<<<< HEAD
    r = loaded_client.post("/predict/visualize", files={"file": ("a.png", png_bytes(), "image/png")})
=======
    r = loaded_client.post(
        "/predict/visualize", files={"file": ("a.png", png_bytes(), "image/png")}
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"


def test_identify_flow(loaded_client, monkeypatch):
<<<<<<< HEAD
    monkeypatch.setattr("app.main.read_spine", lambda crop: {"text": "DUNE HERBERT", "confidence": 0.9})
=======
    monkeypatch.setattr(
        "app.main.read_spine", lambda crop: {"text": "DUNE HERBERT", "confidence": 0.9}
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5

    async def fake_identify(texts):
        return [
            {
                "title": "Dune",
                "authors": ["Frank Herbert"],
                "year": 1965,
                "isbn": "123",
                "match_score": 0.9,
            }
            for _ in texts
        ]

    monkeypatch.setattr("app.main.identify_books", fake_identify)
<<<<<<< HEAD
    r = loaded_client.post("/predict?identify=true", files={"file": ("a.png", png_bytes(), "image/png")})
=======
    r = loaded_client.post(
        "/predict?identify=true", files={"file": ("a.png", png_bytes(), "image/png")}
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
    body = r.json()
    assert r.status_code == 200
    assert body["identified"] == 1
    assert body["detections"][0]["title"] == "Dune"
    assert body["detections"][0]["text"] == "DUNE HERBERT"
