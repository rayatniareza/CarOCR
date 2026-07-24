import pytest
from app.postprocessing.correction import OcrCorrectionPipeline
from app.parsing.field_parser import FieldParser
from app.validation.field_validator import FieldValidator


def test_digit_normalization():
    p_text = "شماره ۱۲۳۴۵"
    normalized = OcrCorrectionPipeline.normalize_digits(p_text)
    assert "12345" in normalized


def test_character_normalization():
    arabic_text = "ي ك ة"
    normalized = OcrCorrectionPipeline.normalize_characters(arabic_text)
    assert "ی ک ه" in normalized


def test_correct_alphanumeric_field():
    raw_vin = "IRAN-123o456i789s"
    corrected = OcrCorrectionPipeline.correct_alphanumeric_field(raw_vin)
    # o -> 0, i -> 1, s -> 5
    assert "IRAN123045617895" in corrected


def test_correct_via_similarity():
    # Fuzzy match color "سفید"
    typo_color = "سفيد" # slightly different Yeh or spelling
    matched, score = OcrCorrectionPipeline.correct_via_similarity(
        typo_color, OcrCorrectionPipeline.VALID_COLORS
    )
    assert matched == "سفید"
    assert score > 0.8


def test_parse_vin():
    texts = ["IRAN", "123O4", "56I78", "9S"]
    vin = FieldParser.parse_vin(texts)
    assert vin == "IRAN123045617895"


def test_parse_numeric():
    texts = ["سال ساخت", "۱۳۹۹"]
    num = FieldParser.parse_numeric(texts)
    assert num == "1399"


def test_validate_vin():
    valid_vin = "IR1234567890ABCDE"
    is_valid, conf, warnings = FieldValidator.validate_vin(valid_vin)
    assert is_valid is True
    assert conf == 1.0
    assert len(warnings) == 0

    invalid_vin = "IR123"
    is_valid, conf, warnings = FieldValidator.validate_vin(invalid_vin)
    assert is_valid is False
    assert conf < 1.0
    assert len(warnings) > 0


def test_validate_field_color():
    res = FieldValidator.validate_field("Color", "سفيد")
    assert res["valid"] is True
    assert res["normalized_value"] == "سفید"
    assert res["confidence"] > 0.8
