import pytest
import numpy as np
import cv2
from app.preprocessing.preprocessor import ImagePreprocessor, CardDetector
from app.templates.template_engine import TemplateEngine
from tests.synthetic_data import create_synthetic_vehicle_card, create_dirty_scene_image


def test_image_preprocessor_resize():
    img = np.zeros((1000, 2000, 3), dtype=np.uint8)
    resized = ImagePreprocessor.resize_image(img, width=1000)
    assert resized.shape[1] == 1000
    assert resized.shape[0] == 500


def test_image_preprocessor_grayscale():
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    gray = ImagePreprocessor.to_grayscale(img)
    assert len(gray.shape) == 2


def test_image_preprocessor_clahe():
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    enhanced = ImagePreprocessor.apply_clahe(img)
    assert enhanced.shape == (100, 100)


def test_image_preprocessor_sharpen():
    img = np.ones((100, 100, 3), dtype=np.uint8) * 128
    sharpened = ImagePreprocessor.sharpen(img)
    assert sharpened.shape == img.shape


def test_card_detector_fallback():
    # If no card is in image, should fallback gracefully
    blank_img = np.ones((500, 500, 3), dtype=np.uint8) * 50
    cropped, pts, meta = CardDetector.detect_card(blank_img)
    assert cropped is not None
    assert meta["detected"] is False
    assert meta["method"] == "full_image_fallback"


def test_template_engine_extract_rois():
    card = create_synthetic_vehicle_card()
    rois = TemplateEngine.extract_rois(card, "VehicleCard")
    assert "VIN" in rois
    assert "EngineNumber" in rois
    assert rois["VIN"].shape[0] > 0
    assert rois["VIN"].shape[1] > 0
