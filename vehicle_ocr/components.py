"""Observed digit/plate component OCR. Missing glyphs are never reconstructed."""
import unicodedata

from .normalization import DIGITS
from .roi import prepare
from .segmentation import ink_runs, plate_groups

PLATE_LETTERS = set("ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی")


def _letter(raw):
    value = unicodedata.normalize("NFKC", raw).strip()
    value = "".join(c for c in value if c not in "\u200c\u200e\u200f" and not "\u064b" <= c <= "\u0652")
    return value if len(value) == 1 and value in PLATE_LETTERS else None


def _digits(crop, read, offset=(0, 0)):
    observations, values = [], []
    runs = ink_runs(crop)
    if len(runs) > 12:
        return None, observations
    for box in runs:
        image, transform = prepare(crop.crop(box), 3)
        profile = {"languages": ["fas"], "psm": 10, "preprocessing": "segmented-glyph/1"}
        recognition = read(image, profile)
        canonical = unicodedata.normalize("NFKC", recognition["rawText"]).translate(DIGITS).strip()
        value = canonical if len(canonical) == 1 and canonical in "0123456789" else None
        observations.append({"box": [box[0] + offset[0], box[1] + offset[1], box[2] + offset[0], box[3] + offset[1]],
                             "coordinateFrame": "field_crop_pixels", "recognition": recognition,
                             "normalizedCandidate": value, "profile": profile, "transform": transform})
        values.append(value)
    complete = values and all(value is not None for value in values)
    return "".join(values) if complete else None, observations


def recognize_components(field, crop, read):
    if field != "plate":
        value, observations = _digits(crop, read)
        expected_length = {"national_id": 10, "model_year": 4}.get(field)
        if expected_length and (value is None or len(value) != expected_length):
            value = None
        return {"rawText": value or "", "engine": "observed-components", "textOrigin": "component_concatenation",
                "components": observations, "tokens": [], "calibratedConfidence": None}
    boxes = plate_groups(crop)
    if len(boxes) != 4:
        return {"rawText": "", "engine": "observed-components", "components": [], "tokens": [],
                "reason": "four_observed_plate_groups_unavailable", "calibratedConfidence": None}
    letter_candidates, observations = [], []
    for index in (1, 2):
        image, transform = prepare(crop.crop(boxes[index]), 3)
        profile = {"languages": ["fas"], "psm": 13, "preprocessing": "plate-letter/1"}
        recognition = read(image, profile)
        value = _letter(recognition["rawText"])
        observations.append({"box": boxes[index], "coordinateFrame": "field_crop_pixels",
                             "role": "letter_probe", "recognition": recognition, "normalizedCandidate": value,
                             "profile": profile, "transform": transform,
                             "normalizationVersion": "plate-letter-presentation/1"})
        if value:
            letter_candidates.append((index, value))
    components = {}
    if len(letter_candidates) == 1:
        index, letter = letter_candidates[0]
        order = (0, 1, 2, 3) if index == 1 else (3, 2, 1, 0)
        components["letter"] = letter
        for role, position, length in (("left", order[0], 2), ("middle", order[2], 3), ("region", order[3], 2)):
            box = boxes[position]
            value, glyphs = _digits(crop.crop(box), read, (box[0], box[1]))
            components[role] = value if value is not None and len(value) == length else None
            observations.append({"role": role, "box": box, "coordinateFrame": "field_crop_pixels",
                                 "normalizedCandidate": components[role], "glyphs": glyphs})
    complete = len(components) == 4 and all(v is not None for v in components.values())
    return {"rawText": " ".join(components[k] for k in ("left", "letter", "middle", "region")) if complete else "",
            "textOrigin": "component_concatenation", "engine": "observed-components",
            "components": observations, "plateComponents": components, "tokens": [],
            "calibratedConfidence": None}
