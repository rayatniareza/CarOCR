import unittest

import cv2
import numpy as np

from texture_features import combine, locate, measure, predict, training_for


class TextureTests(unittest.TestCase):
    def test_blank_abstains_and_does_not_localize(self):
        blank = np.full((340, 410), 128, np.uint8)
        measured, _ = measure(blank)
        self.assertIsNone(locate(blank))
        self.assertEqual(predict(measured["features"], [], "A")["decision"], "Unknown")

    def test_matrix_has_more_edges_than_simple_pad(self):
        grid = np.random.default_rng(42).integers(0, 2, (25, 25), dtype=np.uint8)*255
        grid = cv2.resize(grid, (256, 256), interpolation=cv2.INTER_NEAREST)
        chip = np.full((256, 256), 170, np.uint8)
        cv2.line(chip, (12, 100), (240, 100), 12, 4)
        cv2.line(chip, (140, 16), (140, 220), 12, 4)
        a, maps = measure(grid, True)
        b, _ = measure(chip)
        self.assertGreater(a["features"]["edge_density"], b["features"]["edge_density"])
        self.assertAlmostEqual(sum(a["features"]["lbp_histogram"]), 1.)
        self.assertAlmostEqual(sum(a["features"]["fft_bands"]), 1.)
        self.assertEqual(set(maps), {"gray", "edge", "lbp", "fft", "components"})

    def test_grayscale_localizer_is_bounded(self):
        image = np.full((340, 410), 230, np.uint8)
        cv2.rectangle(image, (95, 65), (280, 225), 45, -1)
        x, y, w, h = locate(image)
        # Canny may place its outer boundary one pixel outside the filled pad.
        for actual, expected in zip((x, y, x+w, y+h), (95, 65, 281, 226)):
            self.assertLessEqual(abs(actual-expected), 1)

    def test_source_exclusion_and_conflict(self):
        train = training_for([("same", "qr", {}), ("other", "wire", {})], "same")
        self.assertEqual(train, [("wire", {})])
        self.assertEqual(combine({"decision": "qr"}, True, True)["decision"], "Ambiguous")
        self.assertEqual(combine({"decision": "qr"}, False, True)["decision"], "Ambiguous")
        self.assertEqual(combine({"decision": "qr"}, False, False)["decision"], "Unknown")
        self.assertEqual(combine({"decision": "wire"}, False, True)["decision"], "wire")


if __name__ == "__main__":
    unittest.main()
