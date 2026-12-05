"""Fixed-Tesseract A/B/C/D comparison on independent synthetic geometry truth."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import time

from PIL import Image, ImageOps

from vehicle_ocr.document_geometry import area, exif_transform, intersection, polygon_iou, project
from vehicle_ocr.evaluation import distance, rate
from vehicle_ocr.geometry import pixels
from vehicle_ocr.localization_audit import audit, save_debug, FIXED_PROFILE
from vehicle_ocr.extraction import png_bytes
from vehicle_ocr.normalization import normalize
from vehicle_ocr.ocr import Tesseract
from vehicle_ocr.roi import prepare
from vehicle_ocr.templates import TemplateRegistry


def _contains(polygon, point):
    # A very small box avoids a separate ray-casting convention at edges.
    x, y = point
    tiny = [[x, y], [x + 1e-4, y], [x + 1e-4, y + 1e-4], [x, y + 1e-4]]
    return area(intersection(tiny, polygon)) > 1e-9


def _corner_error(observed, expected):
    alternatives = []
    for ordering in (expected, list(reversed(expected))):
        for offset in range(4):
            ordered = ordering[offset:] + ordering[:offset]
            alternatives.append(sum(math.dist(a, b) for a, b in zip(observed, ordered)) / 4)
    return min(alternatives)


def run(args):
    root = Path(args.dataset).parent
    dataset = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    if dataset["scope"] != "synthetic_only_not_real_card_accuracy":
        raise ValueError("This public-report runner accepts synthetic fixtures only")
    output = Path(args.output)
    if output.exists():
        raise ValueError("Never overwrite measured results")
    engine, registry = Tesseract(), TemplateRegistry(root / "templates.json")
    rows, records = [], []
    debug_root = Path(args.debug_root) if args.debug_root else None
    if debug_root:
        debug_root.mkdir(exist_ok=False)

    def recognize(image):
        return engine.recognize_region(png_bytes(image), FIXED_PROFILE)

    for case in dataset["cases"]:
        data = (root / case["image"]).read_bytes()
        result, stages = audit(data, registry, engine)
        expected_positive = case["expectedGeometry"] == "localize"
        found = result["status"] == "localized"
        record = {"caseId": case["id"], "expectedGeometry": case["expectedGeometry"],
                  "geometry": result, "times": {"geometry": result["seconds"]},
                  "cornersErrorPixels": _corner_error(result["originalCorners"], case["corners"])
                  if expected_positive and result.get("originalCorners") else None}
        record["orientationCorrect"] = bool(found and result["orientation"]["degreesCCW"] == case["expectedOrientation"])
        record["templateCorrect"] = bool(found and result.get("template", {}).get("id") == case["templateId"])
        if debug_root:
            save_debug(debug_root / case["id"], result, stages)
        if not expected_positive:
            records.append(record)
            continue
        template = next(t for t in registry.templates if t["id"] == case["templateId"])
        with Image.open(io.BytesIO(data)) as decoded:
            raw = decoded.convert("RGB")
            corrected = ImageOps.exif_transpose(decoded).convert("RGB")
            exif = exif_transform(decoded.getexif().get(274, 1), *decoded.size)
        started = time.perf_counter()
        whole = recognize(corrected)
        record["times"]["A"] = time.perf_counter() - started
        # Oracle source geometry is independently known by the renderer.
        oracle = raw.transform(tuple(case["canonicalSize"]), Image.Transform.PERSPECTIVE,
                               case["cardToOriginal"], Image.Resampling.BICUBIC, fillcolor="white")
        for arm in ("B", "C", "D"):
            record["times"][arm] = 0.0
        record["wholeRecognition"] = whole
        for key, gt in case["fields"].items():
            spec = template["fields"][key]
            observations = {}
            source_roi = [project(exif, p) for p in gt["sourcePolygon"]]
            tokens = [t for t in whole["tokens"] if _contains(source_roi,
                       [t["box"][0] + t["box"][2] / 2, t["box"][1] + t["box"][3] / 2])]
            # Oracle token-to-field association scores whole-image recognition;
            # it is not claimed as an automatic whole-image business parser.
            raw_a = " ".join(t["text"] for t in tokens)
            observations["A"] = {"rawText": raw_a, "tokens": tokens}
            f = result["fields"].get(key)
            crop_b = stages["05-template-aligned.png"].crop(f["box"]) if f else None
            crop_c = oracle.crop(pixels(spec["region"], oracle.size))
            for arm, crop in (("B", crop_b), ("C", crop_c), ("D", crop_c)):
                if crop is None:
                    observations[arm] = {"rawText": "", "unavailable": "localization_failed"}
                    continue
                started = time.perf_counter()
                transform = None
                if arm == "D":
                    crop, transform = prepare(crop, 3 if spec["profile"] == "digits" else 2)
                observations[arm] = recognize(crop)
                if transform:
                    observations[arm]["preprocessing"] = transform
                record["times"][arm] += time.perf_counter() - started
            values = {arm: normalize(key, obs["rawText"], bidi_policy=spec.get("bidiPolicy"))["value"]
                      for arm, obs in observations.items()}
            polygon = f["originalPolygon"] if f else []
            iou = polygon_iou(polygon, gt["sourcePolygon"]) if polygon else 0
            ink = gt["inkPolygon"]
            containment = area(intersection(ink, polygon)) / area(ink) if polygon and ink and area(ink) else 0
            foreign = [other["inkPolygon"] for name, other in case["fields"].items()
                       if name != key and other["inkPolygon"]]
            contamination = (sum(area(intersection(p, polygon)) for p in foreign) /
                             sum(area(p) for p in foreign)) if polygon and foreign else 0
            assigned = bool(f and f["assignment"] == "geometry_registered" and iou >= .90
                            and containment >= .99 and contamination < 1e-6 and record["templateCorrect"])
            rows.append({"caseId": case["id"], "field": key, "expected": gt["canonical"],
                         "values": values, "roiIoU": iou, "valueContainment": min(1, containment),
                         "adjacentFieldContamination": contamination, "assignmentCorrect": assigned,
                         "observations": observations})
        records.append(record)
        print(json.dumps({"completedSyntheticCase": case["id"], "localized": found}))

    def metrics(subset):
        result = {}
        for arm in ("A", "B", "C", "D"):
            edits = sum(distance(r["expected"], r["values"][arm] or "") for r in subset)
            chars = sum(len(r["expected"]) for r in subset)
            result[arm] = {"exactMatch": rate(sum(r["expected"] == r["values"][arm] for r in subset), len(subset)),
                           "CER": {"edits": edits, "characters": chars, "value": edits / chars if chars else None}}
        return result
    positives = [r for r in records if r["expectedGeometry"] == "localize"]
    negatives = [r for r in records if r["expectedGeometry"] == "reject"]
    errors = [r["cornersErrorPixels"] for r in positives if r["cornersErrorPixels"] is not None]
    summary = {"fieldRecognition": metrics(rows),
               "perField": {key: metrics([r for r in rows if r["field"] == key]) for key in sorted({r["field"] for r in rows})},
               "cornerErrorMeanPixels": statistics.mean(errors) if errors else None,
               "cornerLocalizationCoverage": rate(len(errors), len(positives)),
               "orientationAccuracy": rate(sum(r["orientationCorrect"] for r in positives), len(positives)),
               "templateIdentificationAccuracy": rate(sum(r["templateCorrect"] for r in positives), len(positives)),
               "invalidCaptureRejection": rate(sum(r["geometry"]["status"] != "localized" for r in negatives), len(negatives)),
               "meanFieldRoiIoU": statistics.mean(r["roiIoU"] for r in rows),
               "meanValueContainment": statistics.mean(r["valueContainment"] for r in rows),
               "meanAdjacentFieldContamination": statistics.mean(r["adjacentFieldContamination"] for r in rows),
               "fieldAssignmentAccuracy": rate(sum(r["assignmentCorrect"] for r in rows), len(rows)),
               "meanSeconds": {arm: statistics.mean(r["times"].get(arm, 0) for r in positives)
                               for arm in ("geometry", "A", "B", "C", "D")}}
    report = {"scope": dataset["scope"], "datasetVersion": dataset["datasetVersion"],
              "settings": FIXED_PROFILE, "engineVersion": engine.version, "modelHashes": engine.model_versions,
              "manifestSha256": hashlib.sha256(Path(args.dataset).read_bytes()).hexdigest(),
              "metricProtocol": {"fieldRoiIoU": .90, "valueContainment": .99, "foreignInkTolerance": 1e-6,
                                 "negativeCapturesScoredSeparately": True,
                                 "A": "whole-image OCR with oracle spatial association for scoring only",
                                 "B": "automatic boundary, pose, template registration and normalized value ROIs",
                                 "C": "independent renderer ground-truth field geometry, no image preprocessing",
                                 "D": "same C regions with field-specific preprocessing; unchanged languages/PSM"},
              "summary": summary, "records": records, "fields": rows,
              "realCardAccuracy": None, "businessAcceptance": "not_performed"}
    with output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="tests/fixtures/geometry_audit/annotations.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--debug-root")
    run(parser.parse_args())
