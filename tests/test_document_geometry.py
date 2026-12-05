import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from vehicle_ocr.document_geometry import (compose, detect_boundary, exif_transform, inverse,
                                           polygon_iou, project, rotation_transform, validate_corners,
                                           synthetic_landmark_clusters)
from vehicle_ocr.label_evidence import observe
from vehicle_ocr.localization_audit import audit, localize_fields, save_debug, STAGES
from vehicle_ocr.templates import TemplateRegistry


class DocumentGeometryTests(unittest.TestCase):
    def test_exif_all_eight_pixel_centers_and_inverse(self):
        source = Image.new("RGB", (5, 3), "white")
        source.putpixel((1, 0), (12, 34, 56))
        transposes = {2: Image.Transpose.FLIP_LEFT_RIGHT, 3: Image.Transpose.ROTATE_180,
                      4: Image.Transpose.FLIP_TOP_BOTTOM, 5: Image.Transpose.TRANSPOSE,
                      6: Image.Transpose.ROTATE_270, 7: Image.Transpose.TRANSVERSE,
                      8: Image.Transpose.ROTATE_90}
        for orientation in range(1, 9):
            with self.subTest(orientation=orientation):
                image = source.transpose(transposes[orientation]) if orientation != 1 else source
                matrix = exif_transform(orientation, *source.size)
                point = project(matrix, [1.5, .5])
                self.assertEqual(image.getpixel((int(point[0]), int(point[1]))), (12, 34, 56))
                recovered = project(inverse(matrix), point)
                self.assertAlmostEqual(recovered[0], 1.5)
                self.assertAlmostEqual(recovered[1], .5)

    def test_composed_original_mapping_roundtrip(self):
        transforms = ([1, 0, -231, 0, 1, -127, 0, 0], rotation_transform(90, (1600, 1200)),
                      [1.2, .02, 30, -.01, .8, 24, .00003, .00002])
        matrix = compose(*transforms)
        for point in ([350, 240], [1500, 1400], [1000, 850]):
            expected = point
            for transform in transforms:
                expected = project(transform, expected)
            actual = project(matrix, point)
            self.assertAlmostEqual(actual[0], expected[0], places=6)
            recovered = project(inverse(matrix), actual)
            self.assertAlmostEqual(recovered[0], point[0], places=6)
            self.assertAlmostEqual(recovered[1], point[1], places=6)

    def test_boundary_with_margins_and_trapezoid(self):
        image = Image.new("RGB", (600, 450), (25, 35, 45))
        corners = [[90, 60], [520, 90], [480, 390], [60, 350]]
        ImageDraw.Draw(image).polygon([tuple(p) for p in corners], fill="white")
        detected, _ = detect_boundary(image)
        self.assertGreater(polygon_iou(detected, corners), .97)

    def test_incomplete_ambiguous_and_featureless_rejected(self):
        for kind in ("clipped", "multiple", "uniform"):
            with self.subTest(kind=kind):
                image = Image.new("RGB", (600, 450), (25, 35, 45))
                draw = ImageDraw.Draw(image)
                if kind == "clipped":
                    draw.rectangle((-10, 70, 430, 380), fill="white")
                if kind == "multiple":
                    draw.rectangle((30, 30, 250, 200), fill="white")
                    draw.rectangle((330, 250, 550, 420), fill="white")
                with self.assertRaises(ValueError):
                    detect_boundary(image)

    def test_polygon_intersection_continuous_edges(self):
        a = [[0, 0], [10, 0], [10, 10], [0, 10]]
        b = [[5, 5], [15, 5], [15, 15], [5, 15]]
        self.assertAlmostEqual(polygon_iou(a, b), 1 / 7)
        self.assertAlmostEqual(polygon_iou(a, list(reversed(b))), 1 / 7)
        self.assertEqual(polygon_iou(a, a), 1)

    def test_bad_corner_annotations_rejected(self):
        for points in ([[0, 0]] * 4, [[-1, 0], [99, 0], [99, 99], [0, 99]],
                       [[0, 0], [99, 99], [99, 0], [0, 99]]):
            with self.assertRaises(ValueError):
                validate_corners(points, (100, 100))

    def test_landmark_clusters_reject_ambiguity_but_ignore_isolated_halo(self):
        template = TemplateRegistry("vehicle_ocr/templates/synthetic-v2.json").templates[0]
        landmarks = template["alignment"]["landmarks"]
        image = Image.new("RGB", (400, 300), "white")
        draw = ImageDraw.Draw(image)
        for item in landmarks:
            x, y = item["point"][0] * 400, item["point"][1] * 300
            draw.rectangle((x - 3, y - 3, x + 3, y + 3), fill=tuple(item["color"]))
        image.putpixel((200, 150), tuple(landmarks[0]["color"]))
        self.assertEqual(len(synthetic_landmark_clusters(image, landmarks)), 4)
        draw.rectangle((200, 150, 210, 160), fill=tuple(landmarks[0]["color"]))
        with self.assertRaises(ValueError):
            synthetic_landmark_clusters(image, landmarks)


class LocalizationPolicyTests(unittest.TestCase):
    def test_registered_geometry_does_not_require_label_ocr(self):
        template = TemplateRegistry("vehicle_ocr/templates/synthetic-v2.json").templates[0]
        result = localize_fields(template, {"tokens": []}, (1600, 1200),
                                 [1, 0, 200, 0, 1, 300, 0, 0], True)
        self.assertEqual(result["usage"]["assignment"], "geometry_registered")
        self.assertEqual(result["usage"]["labelEvidence"], "unreadable_or_unresolved")
        self.assertIsNone(result["usage"]["acceptedValue"])

    def test_contradictory_registered_label_withheld(self):
        template = TemplateRegistry("vehicle_ocr/templates/synthetic-v2.json").templates[0]
        spec = template["fields"]["color"]["labelRegion"]
        token = {"text": "FUEL", "box": [spec[0] * 1600 + 5, spec[1] * 1200 + 5, 70, 20], "lineId": "test"}
        result = localize_fields(template, {"tokens": [token]}, (1600, 1200),
                                 [1, 0, 0, 0, 1, 0, 0, 0], True)
        self.assertEqual(result["color"]["assignment"], "withheld")
        self.assertEqual(result["color"]["labelEvidence"], "contradictory")
        self.assertEqual(localize_fields(template, {"tokens": []}, (1600, 1200),
                                         [1, 0, 0, 0, 1, 0, 0, 0], False)["usage"]["assignment"], "withheld")

    def test_empty_labels_cannot_match_every_field(self):
        self.assertEqual(observe({"tokens": [{"text": "???", "box": [0, 0, 1, 1]}]}), [])

    def test_unverified_manual_annotation_and_debug_not_faked(self):
        image = Image.new("RGB", (300, 220), "white")
        output = io.BytesIO()
        image.save(output, "PNG")
        data = output.getvalue()
        result, stages = audit(data, TemplateRegistry(), None,
                               {"annotationVerified": False, "sourceSha256": hashlib.sha256(data).hexdigest()})
        self.assertEqual(result["status"], "unregistered")
        self.assertEqual(result["fields"], {})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debug"
            save_debug(path, result, stages)
            self.assertTrue(all((path / stage).is_file() for stage in STAGES))
            self.assertEqual(list((path / "fields").iterdir()), [])
            self.assertFalse((path / "07-field-contact-sheet.png").exists())
            self.assertEqual(result["contactSheet"], "unavailable_no_registered_fields")
            metadata = json.loads((path / "debug.json").read_text())
            self.assertEqual(metadata["debugStages"]["05-template-aligned.png"], "unavailable_marked_passthrough")
            with self.assertRaises(ValueError):
                save_debug(path, result, stages)

    def test_verified_source_bound_manual_regions_and_metadata(self):
        image = Image.new("RGB", (300, 220), "white")
        metadata = Image.Exif()
        metadata[274] = 3
        encoded = io.BytesIO()
        image.save(encoded, "PNG", exif=metadata)
        data = encoded.getvalue()
        manual = {"schemaVersion": "manual-card-geometry/1", "annotationVerified": True,
                  "sourceSha256": hashlib.sha256(data).hexdigest(),
                  "coordinateFrame": "exif_corrected_image_pixel_edges",
                  "corners": [[0, 0], [300, 0], [300, 220], [0, 220]],
                  "planeSize": [300, 220], "orientationDegreesCCW": 0, "side": "back",
                  "fields": {"usage": {"region": [.2, .2, .8, .4]}}}
        class NoLabelRecognizer:
            def recognize_region(self, data, profile):
                return {"rawText": "", "tokens": [], "engine": "test-double"}
        result, stages = audit(data, TemplateRegistry(), NoLabelRecognizer(), manual)
        self.assertEqual(result["status"], "localized")
        self.assertEqual(result["registrationScope"], "manual_reference_only")
        self.assertEqual(result["fields"]["usage"]["assignment"], "geometry_registered")
        self.assertEqual(result["acceptedFields"], {})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debug"
            save_debug(path, result, stages)
            self.assertTrue((path / "fields/usage.png").is_file())
            self.assertTrue((path / "07-field-contact-sheet.png").is_file())
            self.assertEqual(result["contactSheet"], "produced_manual_reference")
            with Image.open(path / "01-original.png") as decoded:
                self.assertIsNone(decoded.getexif().get(274))
        manual["sourceSha256"] = "wrong-file"
        rejected, _ = audit(data, TemplateRegistry(), NoLabelRecognizer(), manual)
        self.assertEqual(rejected["status"], "unregistered")
