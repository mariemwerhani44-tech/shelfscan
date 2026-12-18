"""Model definitions. YOLOv8 variants are loaded through Ultralytics.

baseline : yolov8n.pt      (3.2M params, fastest)
advanced : yolov8s.pt / yolov8m.pt, or yolov8s-seg.pt for tilted, tightly packed spines
"""

from ultralytics import YOLO

VARIANTS = {
    "baseline": "yolov8n.pt",
    "advanced": "yolov8s.pt",
    "segmentation": "yolov8s-seg.pt",
}


def build(variant: str = "baseline") -> YOLO:
    return YOLO(VARIANTS[variant])
