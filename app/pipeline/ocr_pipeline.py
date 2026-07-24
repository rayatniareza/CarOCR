import time
import os
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from app.config.config import settings, logger
from app.preprocessing.preprocessor import ImagePreprocessor, CardDetector
from app.templates.template_engine import TemplateEngine
from app.ocr.paddle_engine import PaddleOcrEngine
from app.parsing.field_parser import FieldParser
from app.validation.field_validator import FieldValidator


class DocumentOcrPipeline:
    def __init__(self):
        # Instantiate OCR engine singleton (or lazy loaded)
        self.ocr_engine = PaddleOcrEngine()

    def process_image(
        self,
        image_bytes: bytes,
        document_type: str = "VehicleCard",
        debug: bool = False,
        request_id: str = "unknown"
    ) -> Dict[str, Any]:
        """
        Orchestrates the entire Document AI OCR Pipeline.
        """
        start_time = time.time()

        # 1. Image Upload / Load
        nparr = np.frombuffer(image_bytes, np.uint8)
        original_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if original_img is None:
            raise ValueError("Invalid image file format.")

        h, w = original_img.shape[:2]
        resolution_str = f"{w}x{h}"

        # 2. Image Validation & Resize
        t_prep_start = time.time()
        resized = ImagePreprocessor.resize_image(original_img)

        # 3. Card Detection
        cropped_card, card_poly, detect_meta = CardDetector.detect_card(resized)

        # 4. Deskew & Perspective Correction
        deskewed, skew_angle = ImagePreprocessor.deskew_and_detect_angle(cropped_card)

        # 5. Enhancements (CLAHE & Sharpening)
        enhanced = ImagePreprocessor.apply_clahe(deskewed)
        # Sharpening grayscale can sometimes help, or we can sharpen the color image
        color_enhanced = ImagePreprocessor.sharpen(deskewed)
        grayscale_enhanced = ImagePreprocessor.sharpen(enhanced)

        # Grayscale threshold for alternate binary view
        thresholded = ImagePreprocessor.adaptive_threshold(grayscale_enhanced)

        t_prep_end = time.time()
        prep_duration_ms = int((t_prep_end - t_prep_start) * 1000)

        # 6. ROI Extraction Relative to Template
        template = TemplateEngine.get_template(document_type)
        roi_images = TemplateEngine.extract_rois(deskewed, document_type)

        # 7. OCR Per ROI
        t_ocr_start = time.time()
        fields_results = []
        raw_texts_list = []
        warnings_list = []

        # Ensure PaddleOCR is initialized
        self.ocr_engine.initialize()

        # Perform OCR on every single ROI independently
        for field_name, config in template["fields"].items():
            roi_img = roi_images.get(field_name)
            if roi_img is None or roi_img.size == 0:
                fields_results.append({
                    "name": field_name,
                    "value": "",
                    "confidence": 0.0,
                    "boundingBox": {},
                    "warnings": [f"ROI could not be cropped for {field_name}"]
                })
                continue

            try:
                # Perform OCR
                ocr_output = self.ocr_engine.run_ocr(roi_img)

                # Extract texts
                texts = [item["text"] for item in ocr_output if item["text"]]
                confidences = [item["confidence"] for item in ocr_output]

                raw_roi_text = " ".join(texts)
                if raw_roi_text:
                    raw_texts_list.append(raw_roi_text)

                # Parsers & Validation
                parsed_value = FieldParser.parse_field(field_name, texts)
                val_res = FieldValidator.validate_field(field_name, parsed_value)

                # Determine geometric bounding box in relative or absolute coordinate (we keep simple dict)
                # Let's mock a simple bounding box relative to ROI
                bbox = {
                    "x": 0, "y": 0,
                    "width": roi_img.shape[1], "height": roi_img.shape[0]
                }

                fields_results.append({
                    "name": field_name,
                    "value": val_res["normalized_value"],
                    "confidence": val_res["confidence"],
                    "boundingBox": bbox,
                    "warnings": val_res["warnings"]
                })
            except Exception as e:
                logger.error(f"Failed to process OCR for field: {field_name}", extra={"error": str(e)})
                # Never abort pipeline when one field fails
                fields_results.append({
                    "name": field_name,
                    "value": "",
                    "confidence": 0.0,
                    "boundingBox": {},
                    "warnings": [f"Pipeline error during OCR: {str(e)}"]
                })

        t_ocr_end = time.time()
        ocr_duration_ms = int((t_ocr_end - t_ocr_start) * 1000)

        # 8. Complete Pipeline Metrics & Final Score
        total_duration_ms = int((time.time() - start_time) * 1000)

        valid_confidences = [f["confidence"] for f in fields_results if f["confidence"] > 0]
        overall_confidence = round(sum(valid_confidences) / len(valid_confidences), 2) if valid_confidences else 0.0

        raw_text_combined = " ".join(raw_texts_list)

        # If DebugMode is enabled, save intermediate images to the debug directory
        if debug or settings.DEBUG_MODE:
            self._save_debug_artifacts(
                request_id,
                original_img,
                cropped_card,
                deskewed,
                thresholded,
                roi_images
            )

        # Build final response structure
        response = {
            "success": True,
            "documentType": document_type,
            "overallConfidence": overall_confidence,
            "processingTimeMs": total_duration_ms,
            "fields": fields_results,
            "rawText": raw_text_combined,
            "warnings": warnings_list
        }

        # Log details using Structured Logging without rawText contents
        logger.info(
            "Document AI OCR Process completed.",
            extra={
                "request_id": request_id,
                "processing_time_ms": total_duration_ms,
                "ocr_duration_ms": ocr_duration_ms,
                "preprocessing_duration_ms": prep_duration_ms,
                "image_resolution": resolution_str,
                "confidence": overall_confidence,
                "document_type": document_type,
            }
        )

        return response

    def _save_debug_artifacts(
        self,
        request_id: str,
        original: np.ndarray,
        cropped: np.ndarray,
        deskewed: np.ndarray,
        thresholded: np.ndarray,
        rois: Dict[str, np.ndarray]
    ):
        """
        Saves all debug images to physical paths for troubleshooting.
        """
        debug_path = os.path.join(settings.DEBUG_DIR, request_id)
        os.makedirs(debug_path, exist_ok=True)

        try:
            cv2.imwrite(os.path.join(debug_path, "01_original.jpg"), original)
            cv2.imwrite(os.path.join(debug_path, "02_cropped.jpg"), cropped)
            cv2.imwrite(os.path.join(debug_path, "03_deskewed.jpg"), deskewed)
            cv2.imwrite(os.path.join(debug_path, "04_thresholded.jpg"), thresholded)

            for field_name, roi_img in rois.items():
                if roi_img is not None and roi_img.size > 0:
                    cv2.imwrite(os.path.join(debug_path, f"roi_{field_name}.jpg"), roi_img)

            logger.info(f"Debug artifacts successfully saved to {debug_path}", extra={"request_id": request_id})
        except Exception as e:
            logger.error("Failed to save debug artifacts", extra={"error": str(e), "request_id": request_id})
