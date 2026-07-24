import re
from typing import Dict, Any, Tuple, List
from app.postprocessing.correction import OcrCorrectionPipeline


class FieldValidator:
    """
    Validates field correctness, calculates confidence-score margins,
    and returns localized warnings/normalization details.
    """

    @staticmethod
    def validate_vin(vin: str) -> Tuple[bool, float, List[str]]:
        """
        Validates Iranian VIN details.
        Must be 17 characters, uppercase, containing no invalid chars (I, O, Q are typically excluded from standard ISO VIN,
        but let's check for standard 17 alphanumeric).
        """
        warnings = []
        confidence_modifier = 0.0

        if not vin:
            return False, 0.0, ["VIN is empty"]

        # Basic check
        cleaned = re.sub(r'[^A-Z0-9]', '', vin.upper())
        if len(cleaned) != 17:
            warnings.append(f"VIN length is {len(cleaned)} (expected 17)")
            # Penalize confidence
            confidence_modifier -= 0.4

        # Check standard prefix or patterns if needed, but standard 17-char check is general
        # Check for invalid letters (Q is not allowed in standard VINs, but standard ISO excludes I, O, Q as well.
        # Since we normalize I->1 and O->0, we can check if they are still present.
        invalid_chars = [c for c in ("Q",) if c in cleaned]
        if invalid_chars:
            warnings.append(f"VIN contains typical invalid characters: {', '.join(invalid_chars)}")
            confidence_modifier -= 0.15

        # Final calculated field validity & confidence weighting
        base_confidence = 1.0 + confidence_modifier
        base_confidence = max(0.1, min(1.0, base_confidence))

        is_valid = len(cleaned) == 17 and len(invalid_chars) == 0
        return is_valid, base_confidence, warnings

    @staticmethod
    def validate_color(color: str) -> Tuple[str, float, List[str]]:
        """
        Fuzzy matches color to standard list. Returns normalized value, confidence score, and warnings.
        """
        warnings = []
        if not color:
            return "", 0.0, ["Color is empty"]

        normalized, score = OcrCorrectionPipeline.correct_via_similarity(
            color, OcrCorrectionPipeline.VALID_COLORS
        )

        if score < 0.6:
            warnings.append(f"Low confidence color match for: {color}")

        return normalized, score, warnings

    @staticmethod
    def validate_fuel(fuel: str) -> Tuple[str, float, List[str]]:
        """
        Fuzzy matches fuel to standard list.
        """
        warnings = []
        if not fuel:
            return "", 0.0, ["Fuel is empty"]

        normalized, score = OcrCorrectionPipeline.correct_via_similarity(
            fuel, OcrCorrectionPipeline.VALID_FUELS
        )

        if score < 0.6:
            warnings.append(f"Low confidence fuel match for: {fuel}")

        return normalized, score, warnings

    @staticmethod
    def validate_vehicle_type(vtype: str) -> Tuple[str, float, List[str]]:
        """
        Fuzzy matches vehicle type to standard list.
        """
        warnings = []
        if not vtype:
            return "", 0.0, ["VehicleType is empty"]

        normalized, score = OcrCorrectionPipeline.correct_via_similarity(
            vtype, OcrCorrectionPipeline.VALID_VEHICLE_TYPES
        )

        if score < 0.6:
            warnings.append(f"Low confidence Vehicle Type match for: {vtype}")

        return normalized, score, warnings

    @classmethod
    def validate_field(cls, field_name: str, value: str) -> Dict[str, Any]:
        """
        Runs validations and outputs detailed validation results.
        """
        is_valid = True
        warnings = []
        confidence = 0.85 # default base confidence if parsed but no special validation exists
        normalized_value = value

        if field_name == "VIN":
            is_valid, confidence, warnings = cls.validate_vin(value)
        elif field_name == "Color":
            normalized_value, confidence, warnings = cls.validate_color(value)
        elif field_name == "Fuel":
            normalized_value, confidence, warnings = cls.validate_fuel(value)
        elif field_name == "VehicleType":
            normalized_value, confidence, warnings = cls.validate_vehicle_type(value)
        else:
            # General fallback check (non-empty is valid)
            if not value:
                is_valid = False
                confidence = 0.0
                warnings.append(f"{field_name} is empty")
            else:
                # Basic string length validation
                if len(value) < 2:
                    warnings.append(f"{field_name} is unusually short")
                    confidence = 0.5

        return {
            "valid": is_valid,
            "normalized_value": normalized_value,
            "confidence": round(confidence, 2),
            "warnings": warnings
        }
