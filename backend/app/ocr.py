"""Spine text reading with RapidOCR (ONNX Runtime, no PyTorch needed)."""

import re

import cv2
import numpy as np

LONG_SIDE = 320
_engine = None


def get_engine():
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR

        # Default is limit_type=min/736, which upscales every small crop to 736 px (very slow).
        _engine = RapidOCR(det_limit_type="max", det_limit_side_len=480)
    return _engine


def _prepare(img: np.ndarray, long_side: int = LONG_SIDE) -> np.ndarray:
    """Upscale small crops and boost local contrast (spines are low-resolution and glossy)."""
    h, w = img.shape[:2]
    scale = max(1.0, long_side / max(h, w))
    if scale > 1.0:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
<<<<<<< HEAD
    lab[:, :, 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(lab[:, :, 0])
=======
    lab[:, :, 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(
        lab[:, :, 0]
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def _run(img: np.ndarray):
    result, _ = get_engine()(img)
    if not result:
        return "", 0.0
    text = " ".join(r[1] for r in result)
    conf = float(np.mean([float(r[2]) for r in result]))
    return text, conf


def _alnum(text: str) -> int:
    return len(re.sub(r"[^A-Za-z0-9]", "", text))


def read_spine(crop: np.ndarray) -> dict:
    """Return {"text": str | None, "confidence": float}.

    Tall crops are tried rotated counter-clockwise first (text running top to bottom is the
    most common), then clockwise. We stop early when a reading is confident, which avoids
    most of the OCR passes. Squat crops are read as-is.
    """
    h, w = crop.shape[:2]
    if h > 2.2 * w:
        candidates = [
            cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE),
            cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE),
        ]
    elif h > w:
        candidates = [
            crop,
            cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE),
            cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE),
        ]
    else:
        candidates = [crop]
    best_text, best_conf, best_score = "", 0.0, 0.0
    for cand in candidates:
        text, conf = _run(_prepare(cand))
        score = conf * _alnum(text)
        if score > best_score:
            best_text, best_conf, best_score = text, conf, score
        if conf >= 0.85 and _alnum(text) >= 5:
            break
    if _alnum(best_text) < 3:
        return {"text": None, "confidence": 0.0}
    return {"text": best_text.strip(), "confidence": best_conf}
