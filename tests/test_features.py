import cv2
import numpy as np

from app import features as backend_features
from src.features import image_stats as src_features


def test_black_and_white_images():
    black = src_features.image_stats(np.zeros((100, 200, 3), np.uint8))
    white = src_features.image_stats(np.full((100, 200, 3), 255, np.uint8))
    assert black["brightness"] == 0 and white["brightness"] == 255
    assert black["width"] == 200 and black["height"] == 100


def test_blur_lowers_sharpness():
    img = np.random.default_rng(0).integers(0, 255, (200, 200, 3), dtype=np.uint8)
    blurred = cv2.GaussianBlur(img, (15, 15), 5)
    assert src_features.image_stats(blurred)["sharpness"] < src_features.image_stats(img)["sharpness"]


def test_training_and_serving_features_are_identical():
    """Drift detection compares serving features with training references: they must match exactly."""
    img = np.random.default_rng(1).integers(0, 255, (900, 700, 3), dtype=np.uint8)
    assert backend_features.image_stats(img) == src_features.image_stats(img)
