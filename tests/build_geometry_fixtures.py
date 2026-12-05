"""Additional geometry-only captures; never rewrites V1/V2 fixtures or truth."""
import copy
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageOps

from vehicle_ocr.document_geometry import compose, inverse, project, rotation_transform
from vehicle_ocr.geometry import homography, pixels
from vehicle_ocr.synthetic import render_case
from vehicle_ocr.templates import TemplateRegistry


def build(directory, font):
    root = Path(directory)
    if root.exists():
        raise ValueError("Frozen geometry fixtures cannot be overwritten")
    root.mkdir()
    original = Path("tests/fixtures/synthetic/rendered")
    previous = json.loads((original / "annotations.json").read_text(encoding="utf-8"))
    registry = TemplateRegistry("vehicle_ocr/templates/synthetic-v2.json")
    irregular = copy.deepcopy(registry.templates[0])
    irregular["id"] = "synthetic-irregular-back-v1"
    irregular["anchors"][0]["text"] = "SYNIRREGV1"
    irregular["source"] = "Nonuniform synthetic test rows, not official card coordinates"
    for (key, spec), y in zip(irregular["fields"].items(), (.18, .24, .305, .38, .44, .505, .575, .65, .725, .80, .865)):
        spec["region"][1], spec["region"][3] = y, y + .048
        spec["labelRegion"][1], spec["labelRegion"][3] = y, y + .048
    registry.templates.append(irregular)
    (root / "templates.json").write_text(json.dumps({"schemaVersion": "template-registry/1", "templates": registry.templates},
                                                    ensure_ascii=False, indent=2), encoding="utf-8")
    cases = []
    specifications = [("back", capture) for capture in ("margins", "offcenter", "rotate90", "rotate180",
                                                        "rotate270", "skew", "perspective", "exif6")]
    specifications += [("front", capture) for capture in ("margins", "perspective", "rotate90", "exif2")]
    specifications += [("back", capture) for capture in ("nonuniform", "clipped", "ambiguous", "unsupported")]
    for side, capture in specifications:
        ref = next(c for c in previous["cases"] if c["id"] == side + "-clean")
        template = next(t for t in registry.templates if t["id"] == ref["templateId"])
        if capture == "nonuniform":
            template = irregular
            ref = {**copy.deepcopy(ref), "templateId": irregular["id"], "capture": "clean"}
            data, _ = render_case(ref, registry, font)
            import io
            card = Image.open(io.BytesIO(data)).convert("RGB")
        else:
            path = original / ("back-unsupported.png" if capture == "unsupported" else side + "-clean.png")
            with Image.open(path) as image:
                card = image.convert("RGB")
        width, height = card.size
        canvas_size = (2200, 1700)
        left, top = ((470, 120) if capture == "offcenter" else (200, 220))
        matrix = [1, 0, left, 0, 1, top, 0, 0]
        if capture == "skew":
            angle = math.radians(7)
            c, s, cx, cy = math.cos(angle), math.sin(angle), 1100, 850
            matrix = compose(matrix, [c, s, cx - c * cx - s * cy,
                                      -s, c, cy + s * cx - c * cy, 0, 0])
        elif capture == "perspective":
            matrix = homography([[0, 0], [width, 0], [width, height], [0, height]],
                                [[240, 180], [1800, 130], [1880, 1500], [150, 1430]])
        frame = card.transform(canvas_size, Image.Transform.PERSPECTIVE, inverse(matrix),
                               Image.Resampling.BICUBIC, fillcolor=(25, 35, 45))
        expected_angle, exif = 0, None
        if capture.startswith("rotate"):
            angle = int(capture[6:])
            matrix = compose(matrix, rotation_transform(angle, frame.size))
            frame = frame.rotate(angle, expand=True)
            expected_angle = (360 - angle) % 360
        elif capture == "exif6":
            matrix = compose(matrix, rotation_transform(90, frame.size))
            frame = frame.rotate(90, expand=True)
            exif = 6
        elif capture == "exif2":
            matrix = compose(matrix, [-1, 0, frame.width, 0, 1, 0, 0, 0])
            frame = ImageOps.mirror(frame)
            exif = 2
        elif capture == "clipped":
            # Deliberately cut through a physical card edge, not its background.
            frame = frame.crop((400, 0, frame.width, frame.height))
            matrix = compose(matrix, [1, 0, -400, 0, 1, 0, 0, 0])
        elif capture == "ambiguous":
            frame = Image.new("RGB", (2400, 1800), (25, 35, 45))
            small = card.resize((900, 675))
            frame.paste(small, (100, 100))
            frame.paste(small, (1300, 900))
        identifier = side + "-" + capture
        filename = identifier + ".png"
        if exif:
            metadata = Image.Exif()
            metadata[274] = exif
            frame.save(root / filename, "PNG", exif=metadata)
        else:
            frame.save(root / filename, "PNG")
        fields = {}
        for key, spec in template["fields"].items():
            box = pixels(spec["region"], card.size)
            x0, y0, x1, y1 = box
            roi = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
            ink = ImageOps.invert(card.crop(box).convert("L")).point(lambda v: 255 if v > 80 else 0).getbbox()
            ink_polygon = None
            if ink:
                a, b, c, d = ink
                ink_polygon = [project(matrix, p) for p in ((x0 + a, y0 + b), (x0 + c, y0 + b),
                                                            (x0 + c, y0 + d), (x0 + a, y0 + d))]
            fields[key] = {"canonical": ref["fields"][key]["canonical"], "region": spec["region"],
                           "labelRegion": spec["labelRegion"], "sourcePolygon": [project(matrix, p) for p in roi],
                           "inkPolygon": ink_polygon, "visibility": "legible"}
        cases.append({"id": identifier, "image": filename, "side": side,
                      "templateId": template["id"], "capture": capture, "expectedOrientation": expected_angle,
                      "expectedGeometry": "reject" if capture in {"clipped", "ambiguous", "unsupported"} else "localize",
                      "corners": [project(matrix, p) for p in ((0, 0), (width, 0), (width, height), (0, height))],
                      "cardToOriginal": matrix, "canonicalSize": list(card.size), "fields": fields})
    manifest = {"datasetVersion": "geometry-controlled/1", "scope": "synthetic_only_not_real_card_accuracy",
                "groundTruth": "known renderer geometry, independent of OCR/detection; not human real-card annotations",
                "cases": cases}
    (root / "annotations.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
    (root / "freeze.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
    print("Created 16 additional controlled geometry captures; original baselines unchanged.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True)
    parser.add_argument("--output", default="tests/fixtures/geometry_audit")
    args = parser.parse_args()
    build(args.output, args.font)
