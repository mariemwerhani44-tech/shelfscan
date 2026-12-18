"""Image-level features for drift monitoring. Canonical copy; backend/app/features.py must stay identical (tested)."""

import cv2
import numpy as np

MAX_SIDE = 512


def image_stats(img_bgr: np.ndarray) -> dict:
    h, w = img_bgr.shape[:2]
    scale = MAX_SIDE / max(h, w)
    small = cv2.resize(img_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else img_bgr
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return {
        "width": int(w),
        "height": int(h),
        "brightness": float(gray.mean()),
        "contrast": float(gray.std()),
        "sharpness": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
    }
