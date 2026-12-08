"""Synthetic annotation persistence contract checks; no private data."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("session_server", Path(__file__).with_name("serve-annotation-session.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SessionContractTests(unittest.TestCase):
    def setUp(self):
        self.session = {"templateId": "synthetic", "templateVersion": "1",
                        "canonicalImage": {"width": 1600, "height": 1000, "sha256": "synthetic"},
                        "normalization": {"method": "synthetic", "configuration": {}},
                        "sourceProvenance": {"scope": "synthetic"}}
        self.annotation = {
            **copy.deepcopy(self.session), "schemaVersion": "rectangular-card-rois/1",
            "cardSide": "back", "coordinateFrame": "normalized_image_pixel_edges",
            "referenceApproval": "pending_owner_visual_approval", "annotationCompletionStatus": "in_progress",
            "fields": {k: {"status": "undefined", "readingOrientationDegreesCCW": 0} for k in module.FIELD_KEYS}}

    def test_blank_draft_without_prefilled_coordinates(self):
        module.validate_annotation(self.annotation, self.session)
        self.assertTrue(all("rectangle" not in f for f in self.annotation["fields"].values()))

    def test_narrow_vertical_rectangle_and_reading_orientation_separate(self):
        self.annotation["fields"]["serial_number"] = {
            "status": "defined", "readingOrientationDegreesCCW": 90,
            "rectangle": {"x": 1500, "y": 10, "width": 1, "height": 970}}
        module.validate_annotation(self.annotation, self.session)

    def test_invalid_shapes_and_bounds_rejected(self):
        for rectangle in (
            {"x": 0, "y": 0, "width": 0, "height": 10},
            {"x": -1, "y": 0, "width": 10, "height": 10},
            {"x": 1590, "y": 0, "width": 20, "height": 10},
            {"x": 0, "y": 0, "width": 20, "height": 1001},
            {"x": .5, "y": 0, "width": 20, "height": 10},
            {"x": True, "y": 0, "width": 20, "height": 10},
            {"points": [[0, 0], [1, 1]]},
        ):
            with self.subTest(rectangle=rectangle), self.assertRaises(ValueError):
                value = copy.deepcopy(self.annotation)
                value["fields"]["usage"] = {"status": "defined", "readingOrientationDegreesCCW": 0, "rectangle": rectangle}
                module.validate_annotation(value, self.session)

    def test_values_and_extra_fields_refused(self):
        for mutate in (
            lambda v: v["fields"]["usage"].update(value="private-value-must-not-be-accepted"),
            lambda v: v.update(imageContents="not-allowed"),
            lambda v: v["fields"].update(unknown={}),
            lambda v: v["fields"]["usage"].update(status="not_present", rectangle={"x": 0}),
        ):
            value = copy.deepcopy(self.annotation)
            mutate(value)
            with self.assertRaises(ValueError):
                module.validate_annotation(value, self.session)

    def test_completion_and_reference_identity_validated(self):
        for key, wrong in (("canonicalImage", {"width": 800}), ("sourceProvenance", {}),
                           ("templateId", "another"), ("annotationCompletionStatus", "complete")):
            value = copy.deepcopy(self.annotation)
            value[key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                module.validate_annotation(value, self.session)

    def test_complete_absent_fields_allowed_without_geometry(self):
        for field in self.annotation["fields"].values():
            field["status"] = "not_present"
        self.annotation["annotationCompletionStatus"] = "complete"
        module.validate_annotation(self.annotation, self.session)


if __name__ == "__main__":
    unittest.main()
