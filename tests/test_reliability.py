import hashlib
import json
from pathlib import Path
import unittest

from PIL import Image, ImageDraw

from vehicle_ocr.components import recognize_components
from vehicle_ocr.extraction import select_candidate, accept_field
from vehicle_ocr.normalization import normalize
from vehicle_ocr.validation import validate
from vehicle_ocr.segmentation import plate_groups


def observation(raw, field="color", rules=None, **profile):
    normalized = normalize(field, raw)
    return {"id": raw, "rawText": raw, "normalizedCandidate": normalized["value"],
            "normalization": normalized, "validation": validate(field, normalized["value"], rules),
            "profile": profile}


class ReliabilityRegressionTests(unittest.TestCase):
    def test_baseline_files_unchanged(self):
        frozen = json.loads(Path("docs/quality/recognition-v2-baseline-freeze.json").read_text())
        for name, digest in frozen["files"].items():
            self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(), digest, name)

    def test_development_holdout_groups_and_files_frozen(self):
        root = Path("tests/fixtures/recognition_v2")
        frozen = json.loads((root / "freeze.json").read_text())
        for name, digest in frozen["files"].items():
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest, name)
        dev = json.loads((root / "development/annotations.json").read_text(encoding="utf-8"))
        held = json.loads((root / "holdout/annotations.json").read_text(encoding="utf-8"))
        self.assertFalse({c["groupId"] for c in dev["cases"]} & {c["groupId"] for c in held["cases"]})

    def test_bidi_is_deterministic_scoped_and_idempotent(self):
        policy = "rtl_phrase_latin_suffix"
        for raw in ("A آزمایشی\u200e", "آزمایشی A", "\u200fآزمایشی A\u200e"):
            normalized = normalize("type", raw, bidi_policy=policy)
            self.assertEqual(normalized["value"], "آزمایشی A")
            self.assertEqual(normalize("type", normalized["value"], bidi_policy=policy)["value"], normalized["value"])
        self.assertEqual(normalize("owner_name", "A آزمایشی", bidi_policy=policy)["value"], "A آزمایشی")
        self.assertIn("\u202e", normalize("type", "A\u202e آزمایشی", bidi_policy=policy)["value"])

    def test_empty_primary_exposes_secondary_with_evidence_not_acceptance(self):
        rules = {"vocabularies": {"color": ["WHITE"]}}
        candidates = [observation("", rules=rules), observation("WHITE", rules=rules)]
        selected, reason = select_candidate(candidates, "color")
        self.assertIs(selected, candidates[1])
        self.assertEqual(candidates[0]["rawText"], "")
        self.assertEqual(reason, "unique_nonempty_supported_alternative")
        decision = accept_field("color", [selected, candidates[0]], True, "synthetic",
                                ["alternative_selected_requires_review"])
        self.assertIsNone(decision["acceptedValue"])

    def test_restricted_candidate_does_not_replace_nonempty_invalid_primary(self):
        rules = {"nationalIdKind": "personal10"}
        items = [observation("00000000I9", "national_id", rules),
                 observation("0000000019", "national_id", rules, whitelist="0123456789")]
        self.assertIs(select_candidate(items, "national_id")[0], items[0])

    def test_plausible_numeric_disagreement_is_preserved_and_requires_review(self):
        rules = {"year": {"calendar": "demo", "min": 1300, "max": 1450}}
        candidates = [observation("۱۳۹۰", "model_year", rules),
                      observation("1400", "model_year", rules, segmented=True)]
        selected, reason = select_candidate(candidates, "model_year")
        self.assertEqual(selected["normalizedCandidate"], "1400")
        self.assertEqual(candidates[0]["rawText"], "۱۳۹۰")
        self.assertEqual(reason, "observed_component_recognition")
        self.assertIsNone(accept_field("model_year", [selected, candidates[0]], True, "synthetic")["acceptedValue"])
        ascii_primary = observation("1390", "model_year", rules)
        self.assertIs(select_candidate([ascii_primary, candidates[1]], "model_year")[0], ascii_primary)

    def test_missing_plate_components_are_not_guessed(self):
        image = Image.new("RGB", (200, 80), "white")
        ImageDraw.Draw(image).rectangle((10, 10, 20, 40), fill="black")
        self.assertEqual(plate_groups(image), [])
        result = recognize_components("plate", image, lambda *args: self.fail("No OCR without four observed components"))
        self.assertEqual(result["rawText"], "")
        self.assertEqual(result["reason"], "four_observed_plate_groups_unavailable")

    def test_failed_digit_ocr_is_not_filled(self):
        image = Image.new("RGB", (100, 60), "white")
        ImageDraw.Draw(image).rectangle((10, 10, 20, 40), fill="black")
        result = recognize_components("national_id", image, lambda *args: {"rawText": "I", "engine": "test-double"})
        self.assertEqual(result["rawText"], "")
        self.assertIsNone(result["components"][0]["normalizedCandidate"])
