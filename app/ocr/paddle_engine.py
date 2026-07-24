import numpy as np
from typing import List, Dict, Any
from app.ocr.interface import IOcrEngine
from app.config.config import settings, logger

# We load paddleocr only when needed or on startup to prevent crashing if not available
class PaddleOcrEngine(IOcrEngine):
    def __init__(self):
        self.ocr = None

    def initialize(self) -> None:
        """
        Load PaddleOCR models only once during application startup.
        Never reload models per request.
        """
        if self.ocr is not None:
            return

        try:
            from paddleocr import PaddleOCR
            logger.info("Initializing PaddleOCR with CPU mode.")
            # Use specified language settings. In modern PaddleOCR, standard arguments may differ
            # across versions, so we use kwargs carefully or fallbacks.
            # PaddleOCR may not take standard show_log / use_gpu anymore, let's pass lang and let other defaults apply.
            self.ocr = PaddleOCR(
                lang=settings.OCR_LANG
            )
            logger.info("PaddleOCR successfully initialized.")
        except Exception as e:
            logger.error("Failed to initialize PaddleOCR engine", extra={"error": str(e)})
            raise e

    def run_ocr(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Runs PaddleOCR. If it's not initialized, does it automatically (thread-safe/lazy check).
        """
        if self.ocr is None:
            self.initialize()

        if self.ocr is None:
            # Fallback if initialization totally failed for some reason
            return []

        try:
            # PaddleOCR expects BGR format or path
            # We pass image numpy array
            results = self.ocr.ocr(image, cls=settings.OCR_USE_ANGLE_CLS)

            ocr_results = []
            if not results or results[0] is None:
                return ocr_results

            for line in results[0]:
                box = line[0]  # List of 4 points: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                text, confidence = line[1]
                ocr_results.append({
                    "text": text,
                    "confidence": float(confidence),
                    "box": box
                })
            return ocr_results
        except Exception as e:
            logger.error("PaddleOCR execution failed", extra={"error": str(e)})
            return []
