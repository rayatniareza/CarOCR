import unittest

from PIL import Image, ImageDraw

from tests.test_normalization import PoseDouble, encoded
from vehicle_ocr.image_normalization import BoundaryFailure, NormalizationConfig, card_boundary, normalize
from vehicle_ocr.tight_crop import assess_tight_outline


def rounded_card(size=(800, 600), radius=42):
    """Known complete physical-outline renderer; no exterior straight-side margin."""
    scale = 4
    image = Image.new("RGB", (size[0] * scale, size[1] * scale), (25, 35, 45))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius=radius * scale,
                           fill=(245, 245, 245))
    image = image.resize(size, Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(image)
    for y in range(90, 550, 65):
        draw.rectangle((100, y, 650, y + 8), fill="black")
    return image


class TightCropTests(unittest.TestCase):
    config = NormalizationConfig("synthetic-rounded-4x3", 800, 600, 4 / 3, "known renderer plane")

    def test_complete_zero_margin_rounded_card_uses_observed_extrema(self):
        image = rounded_card()
        points, result = assess_tight_outline(image)
        self.assertIsNotNone(points, result)
        for observed, expected in zip(points, [[0, 0], [800, 0], [800, 600], [0, 600]]):
            self.assertLess(max(abs(a - b) for a, b in zip(observed, expected)), .75)
        points, result = card_boundary(image)
        self.assertEqual(result["captureClass"], "complete_tight_rounded_outline")
        png, result, _ = normalize(encoded(image), PoseDouble(), self.config)
        self.assertIsNotNone(png, result)
        self.assertEqual(result["outputSize"], [800, 600])

    def test_cut_physical_edges_are_rejected(self):
        image = rounded_card()
        for box in ((4, 0, 800, 600), (0, 5, 800, 600), (0, 0, 793, 600),
                    (0, 0, 800, 592), (20, 15, 780, 585), (50, 0, 800, 600)):
            with self.subTest(box=box):
                points, result = assess_tight_outline(image.crop(box))
                self.assertIsNone(points, result)
                self.assertIn(result["reason"], {
                    "rounded_outline_extends_outside_capture",
                    "corner_background_not_independently_established",
                    "complete_corner_arc_not_observed",
                    "corner_arc_not_a_supported_physical_outline",
                    "insufficient_independent_outline_contrast",
                })
                png, result, _ = normalize(encoded(image.crop(box)), PoseDouble(), self.config)
                self.assertIsNone(png, result)

    def test_exact_rectangular_complete_and_incomplete_can_both_be_unproven(self):
        # Renderer truth alone is not image evidence. No outline at file boundary:
        # do not label either a blank complete card or a cropped blank card complete.
        for size in ((800, 600), (780, 600)):
            points, result = assess_tight_outline(Image.new("RGB", size, "white"))
            self.assertIsNone(points)
            self.assertEqual(result["reason"], "insufficient_independent_outline_contrast")

    def test_unrelated_rectangular_photo_and_printed_frame_not_accepted(self):
        image = Image.new("RGB", (800, 600), "white")
        ImageDraw.Draw(image).rounded_rectangle((5, 5, 794, 594), radius=40, outline="black", width=4)
        points, result = assess_tight_outline(image)
        self.assertIsNone(points, result)
        with self.assertRaises(BoundaryFailure) as failure:
            card_boundary(image)
        self.assertEqual(len(failure.exception.candidates), 2)

    def test_differing_corner_curvature_not_certified_as_complete(self):
        image = rounded_card()
        ImageDraw.Draw(image).rectangle((0, 0, 60, 60), fill="white")
        points, result = assess_tight_outline(image)
        self.assertIsNone(points, result)

    def test_orientation_threshold_and_setting_are_unchanged(self):
        class TwoLabels:
            def __init__(self):
                self.calls = 0

            def recognize_region(self, data, profile):
                self.calls += 1
                assert profile == {"languages": ["fas", "eng"], "psm": 11}
                return {"tokens": [{"text": t, "box": [0, 0, 1, 1], "lineId": "test"}
                                   for t in ("USAGE", "SYSTEM")]} if self.calls == 1 else {"tokens": []}
        png, result, _ = normalize(encoded(rounded_card()), TwoLabels(), self.config)
        self.assertIsNone(png, result)
        self.assertEqual(result["reason"], "reading_orientation_ambiguous")
