from typing import Dict, Any, List, Tuple
import numpy as np


class TemplateEngine:
    """
    Template engine for managing multiple document layouts.
    Coordinates are percentage-based (0.0 to 1.0) relative to the normalized/cropped card width and height.
    Avoids hardcoding absolute pixel coordinates.
    """

    # Pre-defined templates for Iranian Vehicle Cards (کارت خودرو)
    # Normalized reference card size could be anything, but we represent regions as percentages:
    # x_min, y_min, x_max, y_max (from 0.0 to 1.0)
    TEMPLATES: Dict[str, Dict[str, Any]] = {
        "VehicleCard": {
            "document_type": "VehicleCard",
            "fields": {
                "VIN": {
                    "roi_pct": [0.02, 0.72, 0.50, 0.88],  # Left-bottom-ish depending on card orientation/side
                    "is_numeric": False,
                    "is_alphanumeric": True
                },
                "EngineNumber": {
                    "roi_pct": [0.55, 0.40, 0.98, 0.52],
                    "is_numeric": True,
                    "is_alphanumeric": True
                },
                "ChassisNumber": {
                    "roi_pct": [0.55, 0.50, 0.98, 0.62],
                    "is_numeric": True,
                    "is_alphanumeric": True
                },
                "VehicleType": {
                    "roi_pct": [0.10, 0.15, 0.50, 0.28],
                    "is_numeric": False,
                    "is_alphanumeric": False
                },
                "Fuel": {
                    "roi_pct": [0.55, 0.15, 0.98, 0.28],
                    "is_numeric": False,
                    "is_alphanumeric": False
                },
                "Color": {
                    "roi_pct": [0.10, 0.28, 0.50, 0.38],
                    "is_numeric": False,
                    "is_alphanumeric": False
                },
                "Capacity": {
                    "roi_pct": [0.55, 0.28, 0.98, 0.38],
                    "is_numeric": True,
                    "is_alphanumeric": False
                },
                "Usage": {
                    "roi_pct": [0.10, 0.38, 0.50, 0.48],
                    "is_numeric": False,
                    "is_alphanumeric": False
                },
                "Model": {
                    "roi_pct": [0.10, 0.48, 0.50, 0.58],
                    "is_numeric": True,
                    "is_alphanumeric": False
                },
                "CardSerial": {
                    "roi_pct": [0.02, 0.02, 0.35, 0.12],
                    "is_numeric": True,
                    "is_alphanumeric": False
                },
                "BarcodeNumber": {
                    "roi_pct": [0.60, 0.02, 0.98, 0.12],
                    "is_numeric": True,
                    "is_alphanumeric": False
                }
            }
        }
    }

    @classmethod
    def get_template(cls, document_type: str) -> Dict[str, Any]:
        """
        Returns the percentage-based field layout configs for a document type.
        """
        return cls.TEMPLATES.get(document_type, cls.TEMPLATES["VehicleCard"])

    @classmethod
    def extract_rois(cls, card_image: np.ndarray, document_type: str) -> Dict[str, np.ndarray]:
        """
        Splits the normalized card image into sub-images (ROIs) according to the template percentages.
        """
        template = cls.get_template(document_type)
        fields = template["fields"]
        h, w = card_image.shape[:2]

        roi_images = {}
        for field_name, config in fields.items():
            x_min_p, y_min_p, x_max_p, y_max_p = config["roi_pct"]

            x1, y1 = int(x_min_p * w), int(y_min_p * h)
            x2, y2 = int(x_max_p * w), int(y_max_p * h)

            # Ensure coordinates are within image boundaries
            x1 = max(0, min(x1, w - 1))
            y1 = max(0, min(y1, h - 1))
            x2 = max(x1 + 1, min(x2, w))
            y2 = max(y1 + 1, min(y2, h))

            roi_images[field_name] = card_image[y1:y2, x1:x2]

        return roi_images
