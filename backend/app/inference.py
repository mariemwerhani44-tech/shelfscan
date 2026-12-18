"""ONNX Runtime wrapper for YOLOv8 detection models (output shape 1 x (4+nc) x N)."""

<<<<<<< HEAD
import hashlib
=======
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
import json
import os
import time
from typing import Dict, List, Tuple

import cv2
import numpy as np
import onnxruntime as ort

PALETTE = [
    (46, 125, 233),
    (60, 180, 75),
    (230, 120, 40),
    (170, 70, 190),
    (40, 190, 200),
    (220, 60, 90),
]


class Detector:
    def __init__(self, model_path: str, meta_path: str = None):
<<<<<<< HEAD
        providers = [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()]
        self.session = ort.InferenceSession(model_path, providers=providers)
        self.input = self.session.get_inputs()[0]
        self.dtype = np.float16 if "float16" in self.input.type else np.float32
        with open(model_path, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()[:8]
        self.version = f"{os.path.basename(model_path)}@{sha}"
=======
        providers = [
            p
            for p in ("CUDAExecutionProvider", "CPUExecutionProvider")
            if p in ort.get_available_providers()
        ]
        self.session = ort.InferenceSession(model_path, providers=providers)
        self.input = self.session.get_inputs()[0]
        self.dtype = np.float16 if "float16" in self.input.type else np.float32
        self.version = os.path.basename(model_path)
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
        self.metadata: Dict = {}
        if meta_path and os.path.exists(meta_path):
            with open(meta_path) as f:
                self.metadata = json.load(f)
        self.size = int(self.metadata.get("input_size", 640))
        self.classes: List[str] = self.metadata.get("classes", ["book"])

    # ---- preprocessing ----
    def _letterbox(self, img: np.ndarray) -> Tuple[np.ndarray, float, Tuple[int, int]]:
        h, w = img.shape[:2]
        r = min(self.size / h, self.size / w)
        nh, nw = round(h * r), round(w * r)
        resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        top, left = (self.size - nh) // 2, (self.size - nw) // 2
        canvas = np.full((self.size, self.size, 3), 114, dtype=np.uint8)
        canvas[top : top + nh, left : left + nw] = resized
        return canvas, r, (left, top)

<<<<<<< HEAD
    def predict(self, img_bgr: np.ndarray, conf: float = 0.25, iou: float = 0.45) -> Tuple[List[dict], float]:
=======
    def predict(
        self, img_bgr: np.ndarray, conf: float = 0.25, iou: float = 0.45
    ) -> Tuple[List[dict], float]:
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
        t0 = time.perf_counter()
        h, w = img_bgr.shape[:2]
        canvas, r, (px, py) = self._letterbox(img_bgr)
        x = canvas[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        out = self.session.run(None, {self.input.name: x.astype(self.dtype)})[0]
        ms = (time.perf_counter() - t0) * 1000

        preds = out[0].astype(np.float32).T  # (N, 4+nc)
        scores = preds[:, 4:]
        cls = scores.argmax(1)
        conf_arr = scores.max(1)
        keep = conf_arr >= conf
        preds, cls, conf_arr = preds[keep], cls[keep], conf_arr[keep]
        if len(preds) == 0:
            return [], ms
        cx, cy, bw, bh = preds[:, 0], preds[:, 1], preds[:, 2], preds[:, 3]
        x1 = np.clip((cx - bw / 2 - px) / r, 0, w)
        y1 = np.clip((cy - bh / 2 - py) / r, 0, h)
        x2 = np.clip((cx + bw / 2 - px) / r, 0, w)
        y2 = np.clip((cy + bh / 2 - py) / r, 0, h)
        boxes_xywh = np.stack([x1, y1, x2 - x1, y2 - y1], 1).tolist()
        idx = cv2.dnn.NMSBoxes(boxes_xywh, conf_arr.tolist(), conf, iou)
        dets = []
        for n, i in enumerate(np.array(idx).flatten()):
            c = int(cls[i])
            dets.append(
                {
                    "id": n,
                    "class_id": c,
                    "label": self.classes[c] if c < len(self.classes) else str(c),
                    "confidence": float(conf_arr[i]),
                    "box": {
                        "x1": float(x1[i]),
                        "y1": float(y1[i]),
                        "x2": float(x2[i]),
                        "y2": float(y2[i]),
                    },
                    "text": None,
                }
            )
        return dets, ms


def draw(img_bgr: np.ndarray, dets: List[dict]) -> np.ndarray:
    out = img_bgr.copy()
    for d in dets:
        b = d["box"]
        color = PALETTE[d["id"] % len(PALETTE)]
        p1, p2 = (int(b["x1"]), int(b["y1"])), (int(b["x2"]), int(b["y2"]))
        cv2.rectangle(out, p1, p2, color, 2)
        label = d.get("title") or d.get("text") or f'{d["label"]} {d["confidence"]:.2f}'
        cv2.putText(
            out,
            label[:24],
            (p1[0], max(12, p1[1] - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            1,
            cv2.LINE_AA,
        )
    return out
