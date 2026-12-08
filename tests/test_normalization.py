import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from vehicle_ocr.document_geometry import project
from vehicle_ocr.image_normalization import (NormalizationConfig, card_boundary, normalize,
                                       save_normalization)


def encoded(image):
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


class PoseDouble:
    """Geometry unit double, not recognition or measured orientation evidence."""
    def __init__(self, angle=0):
        self.angle, self.calls = angle, 0

    def recognize_region(self, data, profile):
        angle = (self.calls % 4) * 90
        self.calls += 1
        return {"tokens": [{"text": text, "box": [0, 0, 1, 1], "lineId": "test"}
                           for text in ("USAGE", "SYSTEM", "TYPE")] if angle == self.angle else []}


class NormalizationTests(unittest.TestCase):
    config = NormalizationConfig("renderer-4x3-v1", 800, 600, 4 / 3, "known test renderer geometry")

    def card(self, margin=80):
        image = Image.new("RGB", (800 + 2 * margin, 600 + 2 * margin), (25, 35, 45))
        card = Image.new("RGB", (800, 600), "white")
        draw = ImageDraw.Draw(card)
        for y in range(90, 550, 65):
            draw.rectangle((100, y, 650, y + 8), fill="black")
        image.paste(card, (margin, margin))
        return image

    def test_external_boundary_subpixel_accuracy_and_tight_complete(self):
        for margin in (2, 80):
            image = self.card(margin)
            corners, evidence = card_boundary(image)
            expected = [[margin, margin], [margin + 800, margin],
                        [margin + 800, margin + 600], [margin, margin + 600]]
            for a, b in zip(corners, expected):
                self.assertLess(max(abs(a[i] - b[i]) for i in (0, 1)), .6)
            self.assertTrue(all(v >= .8 for v in evidence["edgeSupport"]))

    def test_normalize_roundtrip_single_plane_and_original_preserved(self):
        data = encoded(self.card())
        output, result, stages = normalize(data, PoseDouble(), self.config)
        self.assertEqual(result["status"], "normalized", result)
        self.assertEqual(result["outputSize"], [800, 600])
        self.assertEqual(result["sourceSha256"], hashlib.sha256(data).hexdigest())
        for p in ([80, 80], [480, 380], [880, 680]):
            mapped = project(result["transforms"]["originalToNormalized"], p)
            back = project(result["transforms"]["normalizedToOriginal"], mapped)
            self.assertAlmostEqual(back[0], p[0], places=7)
            self.assertAlmostEqual(back[1], p[1], places=7)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "normalization"
            save_normalization(path, data, output, result, stages)
            self.assertEqual((path / "original.png").read_bytes(), data)
            self.assertEqual((path / "normalized.png").read_bytes(), output)
            self.assertTrue((path / "comparison.png").is_file())
            self.assertFalse((path / "snapshots.sqlite3").exists())
            with self.assertRaises(ValueError):
                save_normalization(path, data, output, result, stages)

    def test_cardinal_pose_composition_with_unit_double(self):
        for rotation in (0, 90, 180, 270):
            image = self.card().rotate(rotation, expand=True)
            _, result, _ = normalize(encoded(image), PoseDouble((-rotation) % 360), self.config)
            self.assertEqual(result["status"], "normalized", result)
            self.assertEqual(result["outputSize"], [800, 600])
            self.assertEqual(result["orientation"]["degreesCCW"], (-rotation) % 360)

    def test_invalid_images_and_partial_captures_fail_without_output(self):
        for data in (b"not an image", encoded(self.card().crop((100, 0, 960, 760))),
                     encoded(Image.new("RGB", (800, 600), "white"))):
            output, result, _ = normalize(data, PoseDouble(), self.config)
            self.assertIsNone(output)
            self.assertEqual(result["status"], "rejected")
            self.assertIn("reason", result)
            self.assertNotIn("originalToNormalized", result["transforms"])

    def test_ambiguous_orientation_is_not_forced(self):
        class NoLabels:
            def recognize_region(self, data, profile):
                return {"tokens": []}
        output, result, _ = normalize(encoded(self.card()), NoLabels(), self.config)
        self.assertIsNone(output)
        self.assertEqual(result["reason"], "reading_orientation_ambiguous")

    def test_aspect_not_forced_to_fit_output(self):
        wrong = NormalizationConfig("wrong-shape", 960, 600, 1.6, "test mismatch")
        output, result, _ = normalize(encoded(self.card()), PoseDouble(), wrong)
        self.assertIsNone(output)
        self.assertEqual(result["reason"], "configured_aspect_disagrees_with_frontal_boundary")
        # Default unknown physical shape may not silently stretch a 4:3 card.
        output, result, _ = normalize(encoded(self.card()), PoseDouble())
        self.assertIsNone(output)
        self.assertEqual(result["reason"], "unverified_aspect_outside_provisional_canvas")

    def test_unknown_metric_aspect_fits_isotropically_with_explicit_canvas(self):
        unknown = NormalizationConfig("test-canvas", 800, 600)
        output, result, _ = normalize(encoded(self.card()), PoseDouble(), unknown)
        self.assertIsNotNone(output, result)
        self.assertEqual(result["cardBox"], [0, 0, 800, 600])
        self.assertEqual(result["aspectPolicy"], "preserve_observed_near_rectangular_shape_isotropic_fit")

    def test_bad_configuration_and_no_ocr_leak(self):
        output, result, _ = normalize(encoded(self.card()), PoseDouble(),
                                       NormalizationConfig(width=1))
        self.assertIsNone(output)
        self.assertEqual(result["reason"], "invalid_normalization_dimensions")
        _, result, _ = normalize(encoded(self.card()), PoseDouble(), self.config)
        serialized = json.dumps(result)
        self.assertNotIn("rawText", serialized)
        self.assertNotIn("rawTsv", serialized)
        self.assertNotIn('"fields"', serialized)

    def test_internal_printed_frame_is_not_physical_card_edge(self):
        image = Image.new("RGB", (1000, 800), "white")
        ImageDraw.Draw(image).rectangle((90, 90, 910, 710), outline="black", width=25)
        output, result, _ = normalize(encoded(image), PoseDouble(), self.config)
        self.assertIsNone(output)
        self.assertEqual(result["reason"], "sparse_internal_print_is_not_card_boundary")
