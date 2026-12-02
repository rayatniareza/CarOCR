"""Known printed labels only; never returns recognized personal values."""
import unicodedata

from .templates import label_key

LABELS = {
    "usage": ("کاربری",), "system": ("سیستم",), "type": ("تیپ",),
    "model_year": ("مدل",), "capacity": ("ظرفیت",), "fuel_type": ("سوخت",),
    "color": ("رنگ",), "engine_number": ("موتور",), "chassis_number": ("شاسی",),
    "body_number": ("اتاق",), "serial_number": ("مسلسل",),
    "owner_name": ("مالک",), "national_id": ("ملی",), "plate": ("پلاک",), "vin": ("VIN",),
}


def canonical(text):
    return label_key(unicodedata.normalize("NFKC", text).translate(str.maketrans("يك", "یک")))


def observe(recognition):
    matches = []
    for token in recognition.get("tokens", []):
        key = canonical(token["text"])
        if not key:
            continue
        for field, variants in LABELS.items():
            if key in {canonical(v) for v in variants}:
                matches.append({"field": field, "box": token["box"], "lineId": token["lineId"]})
    return matches
