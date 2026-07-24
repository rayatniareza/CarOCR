import re
from typing import Dict, Any, List
from app.postprocessing.correction import OcrCorrectionPipeline


class FieldParser:
    """
    Parses field values from segmented ROI OCR outputs.
    Avoids skipping field results; always outputs what is detected or raw.
    """

    @staticmethod
    def parse_vin(ocr_texts: List[str]) -> str:
        """
        An Iranian VIN starts with IR, or is standard 17 characters.
        We combine and look for a 17 character alphanumeric pattern.
        """
        combined = "".join(ocr_texts)
        cleaned = OcrCorrectionPipeline.correct_alphanumeric_field(combined)
        # Check if we have standard 17 alphanumeric sequence
        match = re.search(r'[A-Z0-9]{17}', cleaned)
        if match:
            return match.group(0)
        # Fallback: if no exact 17-char match is found, return the cleaned string up to 17 chars or entire
        return cleaned[:17] if len(cleaned) >= 17 else cleaned

    @staticmethod
    def parse_numeric(ocr_texts: List[str]) -> str:
        """
        Extracts only numbers or related numeric elements.
        """
        combined = " ".join(ocr_texts)
        cleaned = OcrCorrectionPipeline.normalize_digits(combined)
        # Keep digits and clean alphabetical letters
        digits_only = re.sub(r'[^0-9]', '', cleaned)
        return digits_only

    @staticmethod
    def parse_text(ocr_texts: List[str]) -> str:
        """
        General Persian/Arabic text parser.
        """
        combined = " ".join(ocr_texts)
        return OcrCorrectionPipeline.clean_text_general(combined)

    @classmethod
    def parse_field(cls, field_name: str, ocr_texts: List[str]) -> str:
        if not ocr_texts:
            return ""

        if field_name == "VIN":
            return cls.parse_vin(ocr_texts)
        elif field_name in ("EngineNumber", "ChassisNumber", "CardSerial", "BarcodeNumber", "Capacity", "Model"):
            # Clean numeric values
            parsed_num = cls.parse_numeric(ocr_texts)
            if not parsed_num:
                return cls.parse_text(ocr_texts)
            return parsed_num
        else:
            # Color, Fuel, VehicleType, Usage etc.
            return cls.parse_text(ocr_texts)
