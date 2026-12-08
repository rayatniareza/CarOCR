"""Synthetic-only actual-Tesseract normalization geometry/printed-row benchmark."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import time

from PIL import Image, ImageDraw, ImageOps

from vehicle_ocr.document_geometry import compose, exif_transform, polygon_iou, project
from vehicle_ocr.image_normalization import NormalizationConfig, normalize, save_normalization
from vehicle_ocr.ocr import Tesseract


def build(path):
    root = Path(path)
    if root.exists():
        raise ValueError("Never overwrite normalization fixtures")
    root.mkdir()
    existing = Path("tests/fixtures/geometry_audit")
    manifest = json.loads((existing / "annotations.json").read_text(encoding="utf-8"))
    cases = []
    for row in manifest["cases"]:
        if row["capture"] == "nonuniform":
            continue  # Another printed layout; not a same-reference consistency case.
        case = {k: row[k] for k in ("id", "side", "image", "capture", "corners", "cardToOriginal", "expectedOrientation")}
        case["expectedStatus"] = "rejected" if row["capture"] in {"clipped", "ambiguous"} else "normalized"
        case["identityScope"] = "not_assessed_even_when_old_template_marker_is_unsupported"
        (root / row["image"]).write_bytes((existing / row["image"]).read_bytes())
        cases.append(case)
    base = Path("tests/fixtures/synthetic/rendered/back-clean.png")
    with Image.open(base) as opened:
        clean = opened.convert("RGB")
    for capture in ("half-resolution", "double-resolution", "tight-complete", "tight-incomplete", "wrong-aspect"):
        card = clean.copy()
        scale = .5 if capture == "half-resolution" else 2 if capture == "double-resolution" else 1
        card = card.resize((round(card.width * scale), round(card.height * scale)), Image.Resampling.BICUBIC)
        if capture == "wrong-aspect":
            card = card.resize((1600, 1000))
        margin = 4 if capture == "tight-complete" else 80
        frame = Image.new("RGB", (card.width + margin * 2, card.height + margin * 2), (25, 35, 45))
        frame.paste(card, (margin, margin))
        matrix = [card.width / clean.width, 0, margin, 0, card.height / clean.height, margin, 0, 0]
        if capture == "tight-incomplete":
            frame = frame.crop((margin + 35, margin + 15, margin + card.width - 30, margin + card.height - 25))
            matrix = compose(matrix, [1, 0, -margin - 35, 0, 1, -margin - 15, 0, 0])
        identifier = "back-" + capture
        frame.save(root / (identifier + ".png"))
        cases.append({"id": identifier, "image": identifier + ".png", "side": "back", "capture": capture,
                      "cardToOriginal": matrix, "expectedOrientation": 0,
                      "corners": [project(matrix, p) for p in ([0, 0], [1600, 0], [1600, 1200], [0, 1200])],
                      "expectedStatus": "rejected" if capture in {"tight-incomplete", "wrong-aspect"} else "normalized"})
    data = {"version": "normalization-captures/1", "scope": "synthetic_only",
            "provenance": "Known renderer transforms; not independent real cards", "cases": cases}
    (root / "annotations.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
    (root / "freeze.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
    return data


def _centroid(image, region):
    width, height = image.size
    bounds = [round(v * (height if i % 2 else width)) for i, v in enumerate(region)]
    left, top, right, bottom = bounds
    gray = image.crop(bounds).convert("L")
    points = [(x + left + .5, y + top + .5) for y in range(gray.height) for x in range(gray.width)
              if gray.getpixel((x, y)) < 90]
    return [statistics.mean(p[k] for p in points) for k in (0, 1)] if points else None


def run(args):
    root, output = Path(args.dataset), Path(args.output)
    data = json.loads((root / "annotations.json").read_text(encoding="utf-8"))
    if data["scope"] != "synthetic_only" or output.exists():
        raise ValueError("Requires synthetic dataset and fresh output")
    output.mkdir()
    registry = json.loads(Path("vehicle_ocr/templates/synthetic-v2.json").read_text(encoding="utf-8"))
    refs, regions = {}, {}
    for side in ("back", "front"):
        with Image.open(Path("tests/fixtures/synthetic/rendered") / (side + "-clean.png")) as image:
            refs[side] = image.convert("RGB")
        template = next(t for t in registry["templates"] if t["side"] == side)
        regions[side] = {key: spec["labelRegion"] for key, spec in template["fields"].items()}
    config = NormalizationConfig(**json.loads(Path(args.config).read_text(encoding="utf-8")))
    engine, records, images = Tesseract(), [], []
    for case in data["cases"]:
        raw = (root / case["image"]).read_bytes()
        png, result, stages = normalize(raw, engine, config)
        save_normalization(output / case["id"], raw, png, result, stages)
        record = {"id": case["id"], "expectedStatus": case["expectedStatus"], "result": result,
                  "featureDeviationsPixels": [], "printedLabelCentroidDeviationsPixels": []}
        if png is not None:
            normalized = Image.open(io.BytesIO(png)).convert("RGB")
            images.append((case["id"], normalized))
            matrix = compose(case["cardToOriginal"], result["transforms"]["originalToNormalized"])
            # Independent renderer label-row centers, not inputs to normalization.
            for key, region in regions[case["side"]].items():
                point = [(region[0] + region[2]) / 2 * 1600, (region[1] + region[3]) / 2 * 1200]
                projected = project(matrix, point)
                record["featureDeviationsPixels"].append(math.dist(projected, point))
                expected_ink = _centroid(refs[case["side"]], region)
                observed_ink = _centroid(normalized, region)
                if expected_ink and observed_ink:
                    record["printedLabelCentroidDeviationsPixels"].append(math.dist(expected_ink, observed_ink))
            record["boundaryIoU"] = polygon_iou(result["originalCorners"], case["corners"])
            record["orientationCorrect"] = result["orientation"]["degreesCCW"] == case["expectedOrientation"]
            record["dimensionsCorrect"] = normalized.size == (config.width, config.height)
        else:
            images.append((case["id"] + " REJECTED", None))
        records.append(record)
        print(json.dumps({"syntheticCase": case["id"], "status": result["status"], "reason": result.get("reason")}))
    feature_errors = [v for row in records for v in row["featureDeviationsPixels"]]
    ink_errors = [v for row in records for v in row["printedLabelCentroidDeviationsPixels"]]
    positives = [row for row in records if row["expectedStatus"] == "normalized"]
    negatives = [row for row in records if row["expectedStatus"] == "rejected"]
    summary = {"validNormalized": sum(r["result"]["status"] == "normalized" for r in positives),
               "validTotal": len(positives), "invalidRejected": sum(r["result"]["status"] == "rejected" for r in negatives),
               "invalidTotal": len(negatives), "featureErrorMeanPixels": statistics.mean(feature_errors) if feature_errors else None,
               "featureErrorMaxPixels": max(feature_errors, default=None),
               "printedLabelCentroidErrorMeanPixels": statistics.mean(ink_errors) if ink_errors else None,
               "printedLabelCentroidErrorMaxPixels": max(ink_errors, default=None),
               "normalizedDimensionsCorrect": sum(r.get("dimensionsCorrect", False) for r in records),
               "orientationCorrect": sum(r.get("orientationCorrect", False) for r in records),
               "meanSeconds": statistics.mean(r["result"]["seconds"] for r in records)}
    report = {"scope": "synthetic_only_not_real_card_accuracy", "summary": summary, "records": records,
              "settings": {"engine": engine.version, "modelHashes": engine.model_versions, "configuration": vars(config)},
              "metricProtocol": "Renderer label-row centers and actual dark-ink label centroids vs clean synthetic reference; no value OCR scoring"}
    (output / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    sheet = Image.new("RGB", (1280, math.ceil(len(images) / 4) * 290), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (name, image) in enumerate(images):
        x, y = (i % 4) * 320, (i // 4) * 290
        draw.text((x + 5, y + 6), name, fill="black")
        if image is not None:
            thumb = image.copy()
            thumb.thumbnail((310, 245))
            sheet.paste(thumb, (x + 5, y + 32))
    sheet.save(output / "normalized-side-by-side.png")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="tests/fixtures/normalization_v1")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--output", default="docs/quality/normalization-synthetic-v1")
    parser.add_argument("--config", default="docs/quality/normalization-synthetic-config.json")
    args = parser.parse_args()
    build(args.dataset) if args.build else run(args)
