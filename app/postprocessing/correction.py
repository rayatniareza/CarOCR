import re
from typing import Dict, List, Tuple, Any
from rapidfuzz import process, fuzz


class OcrCorrectionPipeline:
    """
    Cleans raw OCR texts and corrects common numeric/character confusions and standardizes Persian/Arabic variations.
    """

    # Mappings for common confusing characters/digits
    # Only map character confusions that are unambiguous or required, like 0 <-> O, 1 <-> I, 5 <-> S, 8 <-> B
    # Since VIN excludes standard I, O, Q, we convert O->0, I->1, etc.
    STANDARD_REPLACEMENTS = {
        "O": "0", "o": "0",
        "I": "1", "i": "1",
        "S": "5", "s": "5",
        "B": "8", "b": "8",
    }

    # Normalize Persian and Arabic numerals to English standard digits
    PERS_ARAB_DIGITS = {
        # Persian digits
        "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
        # Arabic digits
        "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
    }

    # Normalize Persian and Arabic letter variations
    PERS_ARAB_CHARS = {
        "ي": "ی",  # Arabic Yeh to Persian Yeh
        "ك": "ک",  # Arabic Keh to Persian Keh
        "ة": "ه",  # Arabic Teh Marbuta to Persian Heh
    }

    # Valid Persian Colors dictionary for RapidFuzz correction
    VALID_COLORS = [
        "سفید", "مشکی", "قرمز", "آبی", "زرد", "سبز", "خاکستری", "قهوه ای", "نقره ای", "بژ", "سرمه ای", "نوک مدادی", "مسی", "طلایی"
    ]

    # Valid Persian Fuel types
    VALID_FUELS = [
        "بنزین", "گازوئیل", "گاز", "دوگانه سوز", "هیبرید", "برقی"
    ]

    # Valid Vehicle types
    VALID_VEHICLE_TYPES = [
        "سواری", "وانت", "کامیون", "کامیونت", "اتوبوس", "مینی بوس", "موتورسیکلت", "کشنده", "تراکتور"
    ]

    @classmethod
    def normalize_digits(cls, text: str) -> str:
        """
        Translates Persian/Arabic numerals to standard ASCII digits.
        """
        for src, dst in cls.PERS_ARAB_DIGITS.items():
            text = text.replace(src, dst)
        return text

    @classmethod
    def normalize_characters(cls, text: str) -> str:
        """
        Normalizes standard Persian/Arabic letters and removes unnecessary control/punctuation marks.
        """
        # First translate digits
        text = cls.normalize_digits(text)
        # Translate letters
        for src, dst in cls.PERS_ARAB_CHARS.items():
            text = text.replace(src, dst)
        return text

    @classmethod
    def clean_text_general(cls, text: str) -> str:
        """
        Standard strip and space normalizer.
        """
        if not text:
            return ""
        text = cls.normalize_characters(text)
        # Replace multiple spaces with a single space
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    @classmethod
    def correct_alphanumeric_field(cls, text: str) -> str:
        """
        Corrects digits confused as letters or vice-versa for strictly English code fields (like VIN).
        Specifically handles preserving "IR" prefix for Iranian VINs.
        """
        text = cls.clean_text_general(text)
        # Convert to uppercase English chars
        text = text.upper()
        # Clean anything not matching english characters or digits
        text = re.sub(r'[^A-Z0-9]', '', text)

        # Apply character replacements (e.g., O -> 0, I -> 1, S -> 5, B -> 8)
        # If it starts with "IR", keep the first "I" as "I"
        starts_with_ir = text.startswith("IR")

        res = []
        for idx, char in enumerate(text):
            if starts_with_ir and idx == 0 and char == "I":
                res.append("I")
            else:
                res.append(cls.STANDARD_REPLACEMENTS.get(char, char))
        return "".join(res)

    @classmethod
    def correct_via_similarity(cls, text: str, choices: List[str]) -> Tuple[str, float]:
        """
        Uses RapidFuzz to match a value against a predefined list of valid options.
        Returns: (matched_value, confidence_score)
        """
        cleaned = cls.clean_text_general(text)
        if not cleaned:
            return "", 0.0

        # Run extraction
        match = process.extractOne(cleaned, choices, scorer=fuzz.token_sort_ratio)
        if match:
            # match format: (string, score, index)
            matched_str, score, _ = match
            return matched_str, score / 100.0
        return cleaned, 0.0
