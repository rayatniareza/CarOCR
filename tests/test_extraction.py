import copy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_slice import TOKEN
from vehicle_ocr.api import Server
from vehicle_ocr.evaluation import evaluate_dataset, score_pairs
from vehicle_ocr.extraction import _text_alignment, accept_field
from vehicle_ocr.geometry import homography, pixels, project
from vehicle_ocr.normalization import normalize
from vehicle_ocr.ocr import Tesseract, resolve_executable
from vehicle_ocr.pipeline import process
from vehicle_ocr.rendering import render_text, verify_font
from vehicle_ocr.synthetic import load_cases, render_case
from vehicle_ocr.templates import TemplateRegistry
from vehicle_ocr.validation import validate

REGISTRY = Path("vehicle_ocr/templates/synthetic-v1.json")
ANNOTATIONS = Path("tests/fixtures/synthetic/annotations.json")
FONT = os.environ.get("SYNTHETIC_FONT")
EXECUTABLE = resolve_executable()


def candidate(field, text, rules=None):
    normalized = normalize(field, text)
    return {"rawText": text, "normalizedCandidate": normalized["value"],
            "normalization": normalized, "validation": validate(field, normalized["value"], rules)}


class NormalizationTests(unittest.TestCase):
    def test_digits_letters_and_leading_zeroes(self):
        self.assertEqual(normalize("national_id", " ۰۰٠۱۲٣۴۵٦۷ ")["value"], "0001234567")
        self.assertEqual(normalize("color", "  سفيد  ")["value"], "سفید")
        self.assertEqual(normalize("owner_name", "علي  كريمي")["value"], "علی کریمی")

    def test_never_repairs_ambiguous_identifiers(self):
        result = normalize("engine_number", "en0O1I5S-۰۰")
        self.assertEqual(result["value"], "EN0O1I5S-00")
        self.assertIn("potentially_ambiguous_identifier_glyph", result["warnings"])
        self.assertEqual(normalize("vin", "ABC DEF")["value"], "ABC DEF")

    def test_controls_preserved_and_flagged(self):
        result = normalize("serial_number", "AB\u202e123")
        self.assertIn("\u202e", result["value"])
        self.assertIn("directional_or_format_control", result["warnings"])

    def test_explicit_controlled_vocabulary_mapping_only(self):
        mapping = {"version": "synthetic-colors/1", "mapping": {"white": "WHITE"}}
        self.assertEqual(normalize("color", "white", mapping)["value"], "WHITE")
        self.assertEqual(normalize("color", "whlte", mapping)["value"], "whlte")
        self.assertEqual(normalize("color", "white")["value"], "white")
        self.assertEqual(normalize("capacity", "۱۲٫۵")["value"], "12.5")
        self.assertEqual(normalize("serial_number", "AB،۱۲")["value"], "AB،12")


class ValidationTests(unittest.TestCase):
    def test_personal_id_checksum_is_not_identity_verification(self):
        rules = {"nationalIdKind": "personal10"}
        for value in ("0000000019", "0000000027"):
            result = validate("national_id", value, rules)
            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["authoritativeVerification"], "not_run")
        for value in ("0000000018", "0000000000", "1111111111", "123", "00000000I9"):
            self.assertEqual(validate("national_id", value, rules)["status"], "fail")
        self.assertEqual(validate("national_id", "0000000019")["status"], "indeterminate")

    def test_vin_syntax_and_jurisdiction_specific_checksum(self):
        for value in ("ZZZAB23C4DE567892", "ZZZAB23C4DE567893"):
            self.assertEqual(validate("vin", value)["status"], "pass")
        self.assertEqual(validate("vin", "ZZZAB23C4DE56789I")["status"], "fail")
        self.assertEqual(validate("vin", "1M8GDM9AXKP042788", {"vinCheckDigit": "north_america"})["status"], "pass")
        self.assertEqual(validate("vin", "1M8GDM9A1KP042788", {"vinCheckDigit": "north_america"})["status"], "fail")

    def test_plate_components_year_and_vocab(self):
        plate = validate("plate", "12 ب 345 67", {"plateGrammar": "ir_civilian_demo"})
        self.assertEqual(plate["components"], {"left": "12", "letter": "ب", "middle": "345", "region": "67"})
        self.assertEqual(validate("plate", "12 ب 34 67", {"plateGrammar": "ir_civilian_demo"})["status"], "fail")
        year = {"year": {"calendar": "solar_hijri_demo", "min": 1300, "max": 1450}}
        self.assertEqual(validate("model_year", "1400", year)["status"], "pass")
        self.assertEqual(validate("model_year", "9999", year)["status"], "fail")
        self.assertEqual(validate("model_year", "1400")["status"], "indeterminate")
        self.assertEqual(validate("color", "WHITE", {"vocabularies": {"color": ["WHITE"]}})["status"], "pass")
        self.assertEqual(validate("color", "BLUE", {"vocabularies": {"color": ["WHITE"]}})["status"], "fail")
        self.assertEqual(validate("capacity", "5")["status"], "indeterminate")
        for key in ("engine_number", "chassis_number", "body_number", "serial_number"):
            self.assertEqual(validate(key, "ABC123")["status"], "indeterminate")

    def test_manufacturer_patterns_require_explicit_source(self):
        rules = {"manufacturerPatterns": {"engine_number": {
            "pattern": r"EN[0-9]{6}", "source": "synthetic-format-example/1"}}}
        self.assertEqual(validate("engine_number", "EN234679", rules)["status"], "pass")
        self.assertEqual(validate("engine_number", "ABC123", rules)["status"], "fail")
        rules["manufacturerPatterns"]["engine_number"]["pattern"] = "(A+)+"
        with self.assertRaises(ValueError):
            validate("engine_number", "ABC123", rules)


class PolicyTests(unittest.TestCase):
    def test_structurally_valid_wrong_identifier_is_not_accepted(self):
        item = candidate("vin", "ZZZAB23C4DE567893")
        self.assertEqual(item["validation"]["status"], "pass")
        decision = accept_field("vin", [item, item], True, "synthetic")
        self.assertIsNone(decision["acceptedValue"])
        self.assertEqual(decision["reviewStatus"], "needs_review")

    def test_acceptance_only_synthetic_low_impact_agreement(self):
        white = candidate("color", "WHITE", {"vocabularies": {"color": ["WHITE"]}})
        blue = candidate("color", "BLUE", {"vocabularies": {"color": ["WHITE", "BLUE"]}})
        self.assertEqual(accept_field("color", [white, white], True, "synthetic")["acceptedValue"], "WHITE")
        for items, assigned, kind, quality in (
            ([white, blue], True, "synthetic", []), ([white, white], False, "synthetic", []),
            ([white, white], True, "real", []), ([white, white], True, "synthetic", ["low_quality"]),
        ):
            self.assertIsNone(accept_field("color", items, assigned, kind, quality)["acceptedValue"])

    def test_whitelist_cannot_promote_a_repaired_value(self):
        bad = candidate("national_id", "00000000I9", {"nationalIdKind": "personal10"})
        repaired = candidate("national_id", "0000000019", {"nationalIdKind": "personal10"})
        decision = accept_field("national_id", [bad, repaired], True, "synthetic")
        self.assertEqual(decision["status"], "invalid")
        self.assertIsNone(decision["acceptedValue"])


class GeometryTests(unittest.TestCase):
    def test_text_landmark_alignment_extension(self):
        from PIL import Image
        import time
        template = copy.deepcopy(TemplateRegistry(REGISTRY).templates[0])
        points = [[.1, .1], [.9, .1], [.9, .9], [.1, .9]]
        template["alignment"] = {
            "kind": "text_anchors",
            "landmarks": [{"point": point, "text": f"ANCHOR{i}"} for i, point in enumerate(points)]}
        tokens = [{"text": f"ANCHOR{i}", "box": [point[0] * 1600 - 20, point[1] * 1200 - 10, 40, 20]}
                  for i, point in enumerate(points)]
        image, transform = _text_alignment(Image.new("RGB", (1600, 1200), "white"), template, None,
                                            {"tokens": tokens}, time.monotonic() + 5)
        self.assertEqual(image.size, (1600, 1200))
        recovered = project(transform["forward"], [800, 600])
        self.assertAlmostEqual(recovered[0], 800)
        self.assertAlmostEqual(recovered[1], 600)

    def test_projective_round_trip(self):
        original = [[0, 0], [100, 0], [100, 80], [0, 80]]
        distorted = [[10, 4], [85, 10], [98, 70], [3, 75]]
        matrix = homography(original, distorted)
        inverse = homography(distorted, original)
        for point in original + [[45, 37]]:
            recovered = project(inverse, project(matrix, point))
            self.assertAlmostEqual(recovered[0], point[0])
            self.assertAlmostEqual(recovered[1], point[1])

    def test_degenerate_geometry_rejected(self):
        with self.assertRaises(ValueError):
            homography([[0, 0]] * 4, [[1, 1]] * 4)

    def test_registry_requires_real_provenance(self):
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
        data["templates"][0]["kind"] = "real"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                TemplateRegistry(path)


class AnnotatedRecognizer:
    """Deterministic contract double; NEVER described as OCR accuracy evidence."""
    def __init__(self, case, template):
        self.case, self.template = case, template
        self.region_index = 0

    def _full(self):
        tokens = []
        size = self.template["size"]
        for anchor in self.template["anchors"]:
            x0, y0, x1, y1 = pixels(anchor["region"], size)
            tokens.append({"text": "UNSUPPORTED" if self.case["capture"] == "unsupported" else anchor["text"],
                           "box": [x0 + 8, y0 + 8, 320, 45], "rawScore": 99, "lineId": "header"})
        for key, spec in self.template["fields"].items():
            x0, y0, x1, y1 = pixels(spec["labelRegion"], size)
            text = "WRONG" if self.case["capture"] == "wrong_label" and key == "color" else spec["label"]
            tokens.append({"text": text, "box": [x0 + 8, y0 + 8, 200, 40], "rawScore": 99, "lineId": key})
        return {"rawText": "DIAGNOSTIC SYNTHETIC", "tokens": tokens, "calibratedConfidence": None,
                "engine": "annotation-double", "engineVersion": "contract-only/1"}

    def recognize(self, image):
        return self._full()

    def recognize_region(self, image, profile, timeout=15):
        if profile["psm"] == 11:
            return self._full()
        if profile.get("preprocessing") == "dedicated-identification-anchor/1":
            return {**self._full(), "rawText": "UNSUPPORTED" if self.case["capture"] == "unsupported"
                    else self.template["anchors"][0]["text"]}
        key = profile.get("fieldKey") or list(self.template["fields"])[self.region_index // 2]
        from PIL import Image
        x0, y0, x1, y1 = pixels(self.template["fields"][key]["region"], self.template["size"])
        with Image.open(io.BytesIO(image)) as decoded:
            assert decoded.width > 0 and decoded.height > 0
        self.region_index += 1
        text = self.case["fields"][key]["raw"]
        return {"rawText": text, "rawTsv": "test-double", "tokens": [], "engine": "annotation-double",
                "rawScoreScale": "test-only", "calibratedConfidence": None}


@unittest.skipUnless(FONT and Path(FONT).is_file(), "set SYNTHETIC_FONT to an approved Persian-capable font")
class RenderedContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = TemplateRegistry(REGISTRY)
        cls.cases = {case["id"]: case for case in load_cases(ANNOTATIONS)["cases"]}

    def run_case(self, identifier, submitted_side=None):
        case = self.cases[identifier]
        template = next(t for t in self.registry.templates if t["id"] == case["templateId"])
        data, annotation = render_case(case, self.registry, FONT)
        result = process({submitted_side or case["side"]: (data, "image/png")},
                         AnnotatedRecognizer(case, template), self.registry)
        return annotation, result

    def test_persian_glyphs_shaping_and_mixed_text(self):
        verify_font(FONT)
        joined, shape = render_text("سلام", (700, 80), FONT)
        spaced, spaced_shape = render_text("س ل ا م", (700, 80), FONT)
        self.assertLess(shape["shapedWidth"], spaced_shape["shapedWidth"])
        self.assertNotEqual(joined.tobytes(), spaced.tobytes())
        annotation, result = self.run_case("back-mixed")
        self.assertTrue(annotation["rendering"]["persianShaping"])
        self.assertEqual(result["fields"]["model_year"]["normalizedCandidate"], "1400")
        self.assertEqual(result["fields"]["capacity"]["normalizedCandidate"], "5")
        self.assertEqual(result["fields"]["type"]["rawText"], "آزمایشی A")

    def test_back_extraction_evidence_and_acceptance(self):
        annotation, result = self.run_case("back-clean")
        self.assertEqual(result["sides"]["back"]["image"]["detectedSide"], "back")
        self.assertEqual(result["sides"]["back"]["recognition"]["rawText"], "DIAGNOSTIC SYNTHETIC")
        for key, ground_truth in annotation["fields"].items():
            field = result["fields"][key]
            self.assertEqual(field["normalizedCandidate"], ground_truth["canonical"], key)
            self.assertGreaterEqual(len(field["candidates"]), 2)
            self.assertEqual(len(field["source"]["sourcePolygon"]), 4)
            self.assertIsNone(field["assignment"]["calibratedConfidence"])
        self.assertEqual(result["acceptedFields"], {"usage": "PERSONAL", "fuel_type": "PETROL", "color": "WHITE"})
        self.assertIsNone(result["fields"]["engine_number"]["acceptedValue"])
        self.assertEqual(result["fields"]["vin"]["status"], "not_submitted")

    def test_rotation_perspective_and_misdeclared_side(self):
        for identifier in ("back-rotated", "back-perspective"):
            _, result = self.run_case(identifier, submitted_side="front")
            self.assertEqual(result["sides"]["front"]["image"]["detectedSide"], "back")
            self.assertEqual(result["fields"]["usage"]["normalizedCandidate"], "PERSONAL")
            self.assertEqual(result["fields"]["usage"]["source"]["submittedSide"], "front")
            self.assertEqual(result["fields"]["vin"]["status"], "not_submitted")

    def test_missing_ambiguous_unsupported_and_incorrect_assignment(self):
        _, missing = self.run_case("back-missing")
        self.assertEqual(missing["fields"]["serial_number"]["status"], "missing")
        _, ambiguous = self.run_case("back-ambiguous")
        self.assertIsNone(ambiguous["fields"]["engine_number"]["acceptedValue"])
        self.assertEqual(ambiguous["fields"]["engine_number"]["rawText"], "EN0O1I5S")
        _, unsupported = self.run_case("back-unsupported")
        self.assertEqual(unsupported["sides"]["back"]["template"]["status"], "unsupported")
        self.assertEqual(unsupported["acceptedFields"], {})
        _, wrong = self.run_case("back-swapped-label")
        self.assertIn("label_assignment_unconfirmed", wrong["fields"]["color"]["reviewReasons"])
        self.assertIsNone(wrong["fields"]["color"]["acceptedValue"])

    def test_low_quality_rejected_without_business_values(self):
        _, result = self.run_case("back-low-quality")
        self.assertEqual(result["acceptedFields"], {})

    def test_ambiguous_template_abstains(self):
        duplicate = copy.deepcopy(self.registry.templates[0])
        duplicate["id"] = "synthetic-back-ambiguous"
        with patch.object(self.registry, "templates", [self.registry.templates[0], duplicate]):
            _, result = self.run_case("back-clean")
        self.assertEqual(result["sides"]["back"]["template"]["status"], "ambiguous")
        self.assertEqual(result["acceptedFields"], {})

    def test_invalid_and_structurally_valid_identifiers_require_review(self):
        _, invalid = self.run_case("front-invalid")
        self.assertEqual(invalid["fields"]["national_id"]["status"], "invalid")
        self.assertEqual(invalid["fields"]["vin"]["status"], "invalid")
        _, other = self.run_case("front-structurally-valid-other")
        for key in ("national_id", "vin"):
            self.assertEqual(other["fields"][key]["validation"]["status"], "pass")
            self.assertIsNone(other["fields"][key]["acceptedValue"])

    def test_front_field_mapping_and_plate_components(self):
        annotation, result = self.run_case("front-clean")
        for key, ground_truth in annotation["fields"].items():
            field = result["fields"][key]
            self.assertEqual(field["normalizedCandidate"], ground_truth["canonical"], key)
            self.assertIsNone(field["acceptedValue"])
        self.assertEqual(result["fields"]["plate"]["structuredCandidate"]["components"],
                         {"left": "12", "letter": "ب", "middle": "345", "region": "67"})

    def test_roi_errors_are_not_reported_as_missing(self):
        from vehicle_ocr.errors import ServiceError
        case = self.cases["back-clean"]
        data, _ = render_case(case, self.registry, FONT)
        recognizer = AnnotatedRecognizer(case, self.registry.templates[0])
        original = recognizer.recognize_region

        def fail_regions(image, profile, timeout=15):
            if profile["psm"] != 11 and profile.get("preprocessing") != "dedicated-identification-anchor/1":
                raise ServiceError("ocr_timeout", 504)
            return original(image, profile, timeout)

        with patch.object(recognizer, "recognize_region", side_effect=fail_regions):
            result = process({"back": (data, "image/png")}, recognizer, self.registry)
        self.assertEqual(result["fields"]["color"]["status"], "uncertain")
        self.assertEqual(result["fields"]["color"]["availability"], "unreadable")
        self.assertIn("ocr_timeout", result["fields"]["color"]["reviewReasons"])
        self.assertEqual(result["acceptedFields"], {})

    def test_cross_side_consistency_preserves_conflicting_evidence(self):
        # A configurable synthetic front version deliberately repeats color.
        registry = copy.deepcopy(self.registry)
        front = registry.templates[1]
        front["fields"]["color"] = {
            "label": "COLOR", "profile": "text",
            "labelRegion": [.06, .82, .32, .87], "region": [.36, .82, .94, .87]}
        front["validation"]["vocabularies"] = {"color": ["WHITE", "BLUE"]}
        front_case = copy.deepcopy(self.cases["front-clean"])
        front_case["fields"]["color"] = {"raw": "BLUE", "canonical": "BLUE"}
        back_case = self.cases["back-clean"]
        front_data, _ = render_case(front_case, registry, FONT)
        back_data, _ = render_case(back_case, registry, FONT)
        front_engine = AnnotatedRecognizer(front_case, front)
        back_engine = AnnotatedRecognizer(back_case, registry.templates[0])

        class PairedRecognizer:
            def __init__(self):
                self.diagnostic_index = 0
                self.full_index = 0
                self.current = None

            def recognize(self, image):
                self.diagnostic_index += 1
                return (front_engine if self.diagnostic_index == 1 else back_engine).recognize(image)

            def recognize_region(self, image, profile, timeout=15):
                if profile["psm"] == 11:
                    self.full_index += 1
                    self.current = front_engine if self.full_index == 1 else back_engine
                return self.current.recognize_region(image, profile, timeout)

        result = process({"front": (front_data, "image/png"), "back": (back_data, "image/png")},
                         PairedRecognizer(), registry)
        self.assertEqual(result["crossChecks"][0]["outcome"], "fail")
        field = result["fields"]["color"]
        self.assertEqual({o["normalizedCandidate"] for o in field["observations"]}, {"WHITE", "BLUE"})
        self.assertIn("cross_side_conflict", field["reviewReasons"])
        self.assertIsNone(field["acceptedValue"])
        self.assertTrue(all(o["acceptedValue"] is None for o in field["observations"]))
        self.assertFalse(any(c["evidence"].get("field") in {"vin", "chassis_number"} for c in result["crossChecks"]))

    def test_document_compatibility_failure(self):
        registry = copy.deepcopy(self.registry)
        registry.templates[0]["validation"]["systemTypeCompatibility"] = {"DEMO": ["OTHER-TYPE"]}
        with patch.object(self, "registry", registry):
            _, result = self.run_case("back-clean")
        self.assertEqual(result["documentChecks"][0]["outcome"], "fail")
        self.assertEqual(result["fields"]["type"]["validation"]["status"], "pass")
        self.assertEqual(result["fields"]["system"]["validation"]["status"], "pass")
        self.assertEqual(result["fields"]["type"]["crossFieldConflicts"][0]["outcome"], "fail")

    def test_budget_exhaustion_preserves_diagnostic_ocr(self):
        case = self.cases["back-clean"]
        data, _ = render_case(case, self.registry, FONT)
        result = process({"back": (data, "image/png")},
                         AnnotatedRecognizer(case, self.registry.templates[0]), self.registry,
                         extraction_budget=0)
        self.assertEqual(result["sides"]["back"]["template"]["status"], "failed")
        self.assertEqual(result["sides"]["back"]["recognition"]["rawText"], "DIAGNOSTIC SYNTHETIC")
        self.assertEqual(result["acceptedFields"], {})

    def test_json_and_multipart_persist_structured_snapshot(self):
        # Existing HTTP transport exercises persisted extraction without using
        # real identifiers or replacing the actual OCR integration tests below.
        from threading import Thread
        from http.client import HTTPConnection
        import base64
        from vehicle_ocr.store import Store
        case = self.cases["back-clean"]
        template = self.registry.templates[0]
        data, _ = render_case(case, self.registry, FONT)
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "results")
            server = Server(0, TOKEN, store, AnnotatedRecognizer(case, template), templates=self.registry)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                json_body = json.dumps({"back": {"contentType": "image/png",
                                                 "data": base64.b64encode(data).decode()}})
                multipart_body = (b'--synthetic\r\nContent-Disposition: form-data; name="back"; filename="synthetic.png"\r\n'
                                  b"Content-Type: image/png\r\n\r\n" + data + b"\r\n--synthetic--\r\n")
                for media, body in (("application/json", json_body),
                                    ("multipart/form-data; boundary=synthetic", multipart_body)):
                    with self.subTest(media=media):
                        server.recognizer = AnnotatedRecognizer(case, template)
                        conn = HTTPConnection("127.0.0.1", server.server_port, timeout=60)
                        try:
                            conn.request("POST", "/v1/vehicle-cards", body,
                                         {"Authorization": "Bearer " + TOKEN, "Content-Type": media})
                            response = conn.getresponse()
                            snapshot = json.loads(response.read())
                            self.assertEqual(response.status, 201)
                            self.assertEqual(snapshot["acceptedFields"]["color"], "WHITE")
                            self.assertEqual(store.get(snapshot["documentId"]), snapshot)
                        finally:
                            conn.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


class EvaluationTests(unittest.TestCase):
    def test_wrong_accepted_values_are_counted_separately(self):
        case = {"id": "metric-unit", "groupId": "synthetic-unit", "side": "back", "capture": "unit",
                "fields": {"color": {"canonical": "WHITE"}, "usage": {"canonical": "PERSONAL"},
                           "fuel_type": {"canonical": "PETROL"}}}
        def field(value, accepted):
            return {"normalizedCandidate": value, "acceptedValue": accepted, "status": "accepted" if accepted else "uncertain",
                    "validation": {"status": "pass"}, "reviewStatus": "not_required" if accepted else "needs_review",
                    "assignment": {"status": "assigned"}}
        snapshot = {"fields": {"color": field("BLUE", "BLUE"), "usage": field("PERSONAL", None),
                               "fuel_type": field("DIESEL", None)}}
        report = score_pairs([(case, snapshot)], "synthetic_unit_only")
        self.assertEqual(report["metrics"]["falseAcceptanceRate"]["value"], 1)
        self.assertEqual(report["metrics"]["acceptedFieldPrecision"]["value"], 0)
        self.assertEqual(report["metrics"]["exactMatch"]["numerator"], 1)
        self.assertEqual(report["metrics"]["counts"]["incorrectUnacceptedCandidates"], 1)
        self.assertEqual(report["metrics"]["counts"]["correctUnacceptedCandidates"], 1)
        self.assertEqual(report["metrics"]["counts"]["acceptedIncorrect"], 1)
        for item in snapshot["fields"].values():
            item["acceptedValue"] = None
        self.assertIsNone(score_pairs([(case, snapshot)], "unit")["metrics"]["falseAcceptanceRate"]["value"])
        self.assertIsNone(score_pairs([(case, snapshot)], "unit")["metrics"]["acceptedFieldPrecision"]["value"])

    def test_absence_and_unscorable_denominators(self):
        case = {"id": "metric-unit", "groupId": "synthetic-unit", "side": "back", "capture": "unit",
                "fields": {"color": {"canonical": None, "visibility": "absent"},
                           "usage": {"canonical": None, "visibility": "unreadable"}}}
        field = {"normalizedCandidate": "WHITE", "acceptedValue": None, "status": "uncertain",
                 "validation": {"status": "pass"}, "reviewStatus": "needs_review"}
        report = score_pairs([(case, {"fields": {"color": field, "usage": field}})], "unit")
        self.assertEqual(report["metrics"]["absentFalseExtractionRate"]["value"], 1)
        self.assertEqual(report["metrics"]["counts"]["unscorable"], 1)
        self.assertIsNone(report["metrics"]["exactMatch"]["value"])


class OcrProfileTests(unittest.TestCase):
    def test_tesseract_cmd_and_explicit_precedence(self):
        with patch.dict(os.environ, {"TESSERACT_CMD": "configured-local-ocr",
                                     "TESSERACT_EXECUTABLE": "legacy-local-ocr"}):
            with patch("vehicle_ocr.ocr.shutil.which", return_value="resolved") as which:
                self.assertEqual(resolve_executable(), "resolved")
                which.assert_called_with("configured-local-ocr")
                resolve_executable("explicit-local-ocr")
                which.assert_called_with("explicit-local-ocr")

    def test_profile_arguments_and_provenance(self):
        engine = object.__new__(Tesseract)
        engine.languages, engine.tessdata = ["fas", "eng"], "synthetic-model-directory"
        engine.version, engine.model_versions = "test-double", {"fas": "fas-hash", "eng": "eng-hash"}
        header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
        with patch.object(engine, "_run", return_value=(header.encode() + b"\n", b"")) as runner:
            result = engine.recognize_region(b"synthetic-image", {
                "languages": ["eng"], "psm": 13, "whitelist": "0123456789IO", "identifier": True}, timeout=3)
        arguments = runner.call_args.args[0]
        self.assertIn("tessedit_char_whitelist=0123456789IO", arguments)
        self.assertIn("load_system_dawg=0", arguments)
        self.assertEqual(runner.call_args.kwargs["timeout"], 3)
        self.assertEqual(result["languages"], ["eng"])
        self.assertEqual(result["modelVersion"], {"eng": "eng-hash"})
        self.assertIsNone(result["calibratedConfidence"])

@unittest.skipUnless(EXECUTABLE and Path(EXECUTABLE).is_file() and FONT and Path(FONT).is_file(),
                     "NOT EXECUTED - ENVIRONMENT BLOCKED: requires local TESSERACT_CMD and SYNTHETIC_FONT")
class ActualOcrIntegrationTests(unittest.TestCase):
    def test_rendered_dataset_before_after_actual_tesseract(self):
        registry = TemplateRegistry("vehicle_ocr/templates/synthetic-v2.json")
        engine = Tesseract(executable=EXECUTABLE, tessdata=os.environ.get("OCR_TESSDATA"))
        dataset = load_cases(ANNOTATIONS)
        with tempfile.TemporaryDirectory() as directory:
            for case in dataset["cases"]:
                image, annotation = render_case(case, registry, FONT)
                path = Path(directory) / (case["id"] + ".png")
                path.write_bytes(image)
                case.update(annotation)
                case["image"] = path.name
            report = evaluate_dataset(dataset, directory, engine, registry)
        # Any incorrect accepted value is reported independently from review.
        self.assertEqual(report["after"]["metrics"]["counts"]["acceptedIncorrect"], 0,
                         json.dumps(report["after"]["rows"], ensure_ascii=True))
        clean = next(item["snapshot"] for item in report["snapshots"] if item["caseId"] == "back-clean")
        for key, expected in dataset["cases"][0]["fields"].items():
            self.assertEqual(clean["fields"][key]["normalizedCandidate"], expected["canonical"], key)
        self.assertEqual(clean["acceptedFields"]["color"], "WHITE")
        for item in report["snapshots"]:
            snapshot = item["snapshot"]
            for key in ("vin", "national_id", "engine_number", "chassis_number", "serial_number"):
                self.assertIsNone(snapshot["fields"][key]["acceptedValue"])
            if item["caseId"] in {"back-unsupported", "back-low-quality"}:
                self.assertEqual(snapshot["acceptedFields"], {})
