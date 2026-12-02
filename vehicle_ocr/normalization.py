"""Versioned canonical candidates; never modifies recognition evidence."""
import re
import unicodedata

VERSION = "safe-canonical/2"
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
IDENTIFIERS = {"national_id", "vin", "engine_number", "chassis_number", "body_number", "serial_number"}
PERSIAN = str.maketrans({"ك": "ک", "ي": "ی", "ى": "ی"})
PUNCTUATION = str.maketrans({"،": ",", "؛": ";", "٫": ".", "٬": ","})


def normalize(field, raw, vocabulary=None, bidi_policy=None):
    value = unicodedata.normalize("NFKC", raw).translate(DIGITS)
    operations, warnings = [], []
    if value != raw:
        operations.append("nfkc_and_decimal_digits")
    if bidi_policy == "rtl_phrase_latin_suffix" and field in {"type", "system"}:
        # Explicit template policy, not universal reordering of personal text.
        cleaned = value.replace("\u200e", "").replace("\u200f", "")
        if cleaned != value:
            operations.append("remove_directional_marks")
        words = cleaned.split()
        rtl = [w for w in words if any(unicodedata.bidirectional(c) == "AL" for c in w)]
        latin = [w for w in words if re.fullmatch(r"[A-Za-z0-9._/-]+", w)]
        if rtl and latin and len(rtl) + len(latin) == len(words):
            cleaned = " ".join(rtl + latin)
            if cleaned != value:
                operations.append("rtl_phrase_latin_suffix/1")
        value = cleaned
    if any(unicodedata.category(c) == "Cf" for c in value):
        # ZWNJ is meaningful in Persian words; preserve it. Directional controls
        # are not silently discarded even when they came from the OCR engine.
        if any(unicodedata.category(c) == "Cf" and c != "\u200c" for c in value):
            warnings.append("directional_or_format_control")
    if any(unicodedata.category(c) == "Cc" and not c.isspace() for c in value):
        warnings.append("unexpected_control_character")
    spaced = re.sub(r"\s+", " ", value).strip()
    if spaced != value:
        operations.append("whitespace")
    value = spaced
    if field in IDENTIFIERS:
        upper = "".join(c.upper() if "a" <= c <= "z" else c for c in value)
        if upper != value:
            operations.append("ascii_uppercase")
        value = upper
        if " " in value:
            warnings.append("identifier_internal_whitespace")
        if field != "national_id" and any(c in value for c in "O0I1B8S5"):
            warnings.append("potentially_ambiguous_identifier_glyph")
    else:
        persian = value.translate(PERSIAN)
        if persian != value:
            operations.append("persian_letter_variants")
        value = persian
        punctuation = value.translate(PUNCTUATION)
        if punctuation != value:
            operations.append("punctuation_forms")
        value = punctuation
    if vocabulary is not None and value in vocabulary["mapping"]:
        canonical = vocabulary["mapping"][value]
        if canonical != value:
            operations.append("controlled_vocabulary:" + vocabulary["version"])
        value = canonical
    return {"version": VERSION, "value": value or None, "operations": operations, "warnings": warnings}
