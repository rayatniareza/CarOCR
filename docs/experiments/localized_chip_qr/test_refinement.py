"""Synthetic-only tests for refinement, evidence gates and frozen decisions."""
import unittest

import cv2
import numpy as np

from refinement import evidence, probe, propose, representations


class RefinementTests(unittest.TestCase):
    def setUp(self):
        cv2.setNumThreads(1)
        self.chip = np.full((340, 410, 3), (185, 205, 190), np.uint8)
        cv2.rectangle(self.chip, (105, 70), (300, 240), (218, 174, 79), -1)
        for y in (122, 184):
            cv2.line(self.chip, (110, y), (295, y), (50, 45, 38), 4)
        cv2.line(self.chip, (200, 75), (200, 235), (50, 45, 38), 4)

    def test_chip_and_non_mutation(self):
        before = self.chip.copy()
        self.assertIn("original", evidence(probe(self.chip))["wire"])
        np.testing.assert_array_equal(self.chip, before)

    def test_color_only_not_chip(self):
        self.chip[70:241, 105:301] = [218, 174, 79]
        self.assertFalse(evidence(probe(self.chip))["wire"])

    def test_qr_without_decode(self):
        fixture = cv2.QRCodeEncoder_create().encode("SYNTHETIC DEVELOPMENT TEST")
        symbol = cv2.resize(fixture, (220, 220), interpolation=cv2.INTER_NEAREST)
        image = np.full_like(self.chip, 255)
        image[60:280, 95:315] = symbol[:, :, None]
        self.assertIn("gray", evidence(probe(image))["qr"])

    def test_blank_remains_unknown(self):
        self.assertEqual(evidence(probe(np.full_like(self.chip, 180))), {"qr": [], "wire": []})

    def test_enhancements_keep_origin(self):
        enhanced = representations(self.chip)
        self.assertEqual(enhanced["illumination"].shape, self.chip.shape)
        self.assertEqual(enhanced["scaled"].shape, (510, 615))
        np.testing.assert_array_equal(enhanced["original"], self.chip)

    def test_no_majority_override(self):
        qr = {"qr": {"gray": {"geometry": [1], "finders": []}}, "chip": {}}
        chip = {"qr": {}, "chip": {"original": {"positive": True}}}
        self.assertEqual(propose("Unknown", False, qr, [qr] * 10 + [chip], True)["decision"], "Ambiguous")

    def test_owner_baseline_and_unresolved_gate(self):
        blank = {"qr": {}, "chip": {}}
        report = propose("QR-type", True, blank, [blank], True)
        self.assertEqual(report["decision"], "QR-type")
        self.assertTrue(report["wouldChangeConfirmed"])
        self.assertEqual(propose("Ambiguous", False, blank, [blank], False)["decision"], "Ambiguous")
        self.assertEqual(propose("Normalization failed", False, None, [], False)["decision"], "Normalization failed")


if __name__ == "__main__":
    unittest.main()
