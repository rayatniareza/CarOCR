"""Actual-Tesseract tests on synthetic zero-margin complete and clipped cards."""
import argparse
import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from vehicle_ocr.document_geometry import compose, project, rotation_transform
from vehicle_ocr.image_normalization import NormalizationConfig, normalize, save_normalization
from vehicle_ocr.ocr import Tesseract


def _rounded_reference():
    with Image.open("tests/fixtures/synthetic/rendered/back-clean.png") as original:
        image = original.convert("RGB")
    mask = Image.new("L", (image.width * 4, image.height * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), radius=70 * 4, fill=255)
    mask = mask.resize(image.size, Image.Resampling.LANCZOS)
    return Image.composite(image, Image.new("RGB", image.size, (25, 35, 45)), mask)


def run(output):
    root = Path(output)
    if root.exists():
        raise ValueError("Never overwrite measured tight-crop results")
    root.mkdir()
    engine = Tesseract()
    config = NormalizationConfig("known-synthetic-rounded-4x3", 1600, 1200, 4 / 3,
                                 "synthetic renderer only; not real-card aspect evidence")
    reference = _rounded_reference()
    cases = []
    for angle in (0, 90, 180, 270):
        cases.append(("complete-rotate" + str(angle), reference.rotate(angle, expand=True),
                      "normalize", rotation_transform(angle, reference.size), "PNG"))
    cases.append(("complete-half-resolution", reference.resize((800, 600), Image.Resampling.LANCZOS),
                  "normalize", [.5, 0, 0, 0, .5, 0, 0, 0], "PNG"))
    cases.append(("complete-jpeg", reference, "normalize", [1, 0, 0, 0, 1, 0, 0, 0], "JPEG"))
    for name, box in (("left", (8, 0, 1600, 1200)), ("top", (0, 8, 1600, 1200)),
                      ("right", (0, 0, 1592, 1200)), ("bottom", (0, 0, 1600, 1192)),
                      ("all", (40, 30, 1560, 1170))):
        cases.append(("incomplete-" + name, reference.crop(box), "reject_clipped",
                      [1, 0, -box[0], 0, 1, -box[1], 0, 0], "PNG"))
    cases.append(("complete-rectangular-no-visible-outline", Image.open("tests/fixtures/synthetic/rendered/back-clean.png").convert("RGB"),
                  "reject_ambiguous_complete_truth_not_observable", None, "PNG"))
    cases.append(("blank-rectangle", Image.new("RGB", (1600, 1200), "white"), "reject_ambiguous", None, "PNG"))
    rows, montage = [], Image.new("RGB", (1200, math.ceil(len(cases) / 4) * 260), "white")
    draw = ImageDraw.Draw(montage)
    for index, (name, image, expected, renderer, format_name) in enumerate(cases):
        stream = io.BytesIO()
        image.save(stream, format_name, **({"quality": 95} if format_name == "JPEG" else {}))
        data = stream.getvalue()
        png, result, stages = normalize(data, engine, config)
        save_normalization(root / name, data, png, result, stages)
        row = {"case": name, "expected": expected, "result": result,
               "normalized": png is not None, "passed": (png is not None) == (expected == "normalize")}
        if png and renderer:
            total = compose(renderer, result["transforms"]["originalToNormalized"])
            points = [[x, y] for x in (100, 800, 1500) for y in (100, 400, 800, 1100)]
            row["maxIndependentPointDeviationPixels"] = max(math.dist(project(total, p), p) for p in points)
        rows.append(row)
        x, y = index % 4 * 300, index // 4 * 260
        draw.text((x + 5, y + 5), name[:40], fill="black")
        draw.text((x + 5, y + 22), "NORMALIZED" if png else "REJECTED", fill="green" if png else "red")
        if png:
            thumb = Image.open(io.BytesIO(png)).convert("RGB")
            thumb.thumbnail((290, 215))
            montage.paste(thumb, (x + 5, y + 42))
        print(json.dumps({"syntheticCase": name, "normalized": png is not None,
                          "expected": expected, "passed": row["passed"], "reason": result.get("reason")}))
    summary = {"completeRoundedNormalized": sum(r["normalized"] for r in rows if r["expected"] == "normalize"),
               "completeRoundedTotal": sum(r["expected"] == "normalize" for r in rows),
               "clippedRejected": sum(not r["normalized"] for r in rows if r["expected"] == "reject_clipped"),
               "clippedTotal": sum(r["expected"] == "reject_clipped" for r in rows),
               "unprovenRectanglesRejected": sum(not r["normalized"] for r in rows if r["expected"].startswith("reject_ambiguous")),
               "allExpectationsMatched": all(r["passed"] for r in rows),
               "maxIndependentPointDeviationPixels": max((r.get("maxIndependentPointDeviationPixels", 0) for r in rows), default=None)}
    report = {"scope": "synthetic_tight_outline_not_real_accuracy", "summary": summary, "records": rows,
              "engineVersion": engine.version, "modelHashes": engine.model_versions,
              "normalizationConfiguration": vars(config)}
    (root / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    montage.save(root / "tight-crop-side-by-side.png")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    run(parser.parse_args().output)
