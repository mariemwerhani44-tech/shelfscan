import asyncio
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

import cv2
import numpy as np
import onnxruntime as ort
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .books import identify_books
from .inference import Detector, draw
from .ocr import get_engine, read_spine
from .schemas import HealthResponse, ModelMetadata, PredictResponse

logger = logging.getLogger("shelfscan")
MODEL_PATH = os.getenv("MODEL_PATH", "/models/best.onnx")
META_PATH = os.getenv("META_PATH", "/models/metadata.json")
OCR_WORKERS = int(os.getenv("OCR_WORKERS", "4"))
OCR_MIN_CONF = float(os.getenv("OCR_MIN_CONF", "0.6"))
WARMUP_OCR = os.getenv("WARMUP_OCR", "1") == "1"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.detector = None
    if os.path.exists(MODEL_PATH):
        try:
            app.state.detector = Detector(MODEL_PATH, META_PATH)
            logger.info("Model loaded: %s", MODEL_PATH)
        except Exception:  # noqa: BLE001
            logger.exception("Could not load model")
    else:
        logger.warning("No model at %s", MODEL_PATH)
    if WARMUP_OCR:  # load OCR models now so the first scan is not slow
        asyncio.get_running_loop().run_in_executor(None, get_engine)
    yield


app = FastAPI(
    title="ShelfScan API",
    description="Detect book spines on a shelf photo, read them and identify the books.",
    version="2.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


def get_detector(request: Request) -> Detector:
    det = request.app.state.detector
    if det is None:
        raise HTTPException(status_code=503, detail="Model is not loaded yet")
    return det


async def read_image(file: UploadFile) -> np.ndarray:
    data = await file.read()
    img = (
        cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    )
    if img is None:
        raise HTTPException(status_code=400, detail="File is not a valid image")
    return img


def _read_one(img: np.ndarray, d: dict) -> None:
    h, w = img.shape[:2]
    b = d["box"]
    pad_x, pad_y = 0.03 * (b["x2"] - b["x1"]), 0.01 * (b["y2"] - b["y1"])
    x1, x2 = int(max(0, b["x1"] - pad_x)), int(min(w, b["x2"] + pad_x))
    y1, y2 = int(max(0, b["y1"] - pad_y)), int(min(h, b["y2"] + pad_y))
    crop = img[y1:y2, x1:x2]
    if crop.size == 0:
        return
    out = read_spine(crop)
    d["text"], d["ocr_confidence"] = out["text"], out["confidence"]


def read_all_spines(img: np.ndarray, dets: list) -> None:
    """Run OCR on every detected spine in parallel (in place)."""
    with ThreadPoolExecutor(max_workers=OCR_WORKERS) as pool:
        list(pool.map(lambda d: _read_one(img, d), dets))


async def analyse(
    det: Detector, img: np.ndarray, conf: float, iou: float, ocr: bool, identify: bool
):
    timings = {"ocr_ms": 0.0, "lookup_ms": 0.0}
    dets, ms = await run_in_threadpool(det.predict, img, conf, iou)
    if (ocr or identify) and dets:
        t = time.perf_counter()
        await run_in_threadpool(read_all_spines, img, dets)
        timings["ocr_ms"] = round((time.perf_counter() - t) * 1000, 2)
    if identify and dets:
        t = time.perf_counter()
        texts = [
            d["text"] if (d.get("ocr_confidence") or 0) >= OCR_MIN_CONF else None
            for d in dets
        ]
        matches = await identify_books(texts)
        for d, m in zip(dets, matches):
            if m:
                d.update(m)
        timings["lookup_ms"] = round((time.perf_counter() - t) * 1000, 2)
    return dets, ms, timings


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health(request: Request):
    det = request.app.state.detector
    return HealthResponse(
        status="ok" if det else "model_not_loaded",
        model_loaded=det is not None,
        model_version=det.version if det else None,
        gpu_available="CUDAExecutionProvider" in ort.get_available_providers(),
    )


@app.get("/model/metadata", response_model=ModelMetadata, tags=["system"])
def metadata(det: Detector = Depends(get_detector)):
    m = det.metadata
    return ModelMetadata(
        name=m.get("name", "shelfscan-detector"),
        architecture=m.get("architecture", "yolov8"),
        input_size=det.size,
        classes=det.classes,
        metrics=m.get("metrics", {}),
        latency=m.get("latency", {}),
    )


@app.post("/predict", response_model=PredictResponse, tags=["inference"])
async def predict(
    file: UploadFile = File(...),
    conf: float = Query(0.25, ge=0.01, le=1.0),
    iou: float = Query(0.45, ge=0.1, le=1.0),
    ocr: bool = Query(False, description="Read the text on each spine"),
    identify: bool = Query(
        False, description="Read spines AND match them to real books (needs internet)"
    ),
    det: Detector = Depends(get_detector),
):
    t0 = time.perf_counter()
    img = await read_image(file)
    dets, ms, timings = await analyse(det, img, conf, iou, ocr, identify)
    return PredictResponse(
        count=len(dets),
        identified=sum(1 for d in dets if d.get("title")),
        detections=dets,
        image_width=img.shape[1],
        image_height=img.shape[0],
        inference_ms=round(ms, 2),
        server_ms=round((time.perf_counter() - t0) * 1000, 2),
        **timings,
    )


@app.post("/predict/visualize", tags=["inference"], response_class=Response)
async def predict_visualize(
    file: UploadFile = File(...),
    conf: float = Query(0.25, ge=0.01, le=1.0),
    iou: float = Query(0.45, ge=0.1, le=1.0),
    identify: bool = Query(False),
    det: Detector = Depends(get_detector),
):
    img = await read_image(file)
    dets, _, _ = await analyse(det, img, conf, iou, False, identify)
    ok, png = cv2.imencode(".png", draw(img, dets))
    return Response(content=png.tobytes(), media_type="image/png")
