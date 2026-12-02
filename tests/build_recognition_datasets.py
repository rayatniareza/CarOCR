"""Freeze disjoint synthetic development/holdout groups before OCR optimization."""
import hashlib
import json
from pathlib import Path
import random

from vehicle_ocr.synthetic import render_case
from vehicle_ocr.templates import TemplateRegistry


def build(root, font):
    root = Path(root)
    if root.exists():
        raise ValueError("Never overwrite frozen recognition datasets")
    root.mkdir()
    registry = TemplateRegistry("vehicle_ocr/templates/synthetic-v1.json")
    for split, seed in (("development", 20261202), ("holdout", 871903)):
        rng = random.Random(seed)
        directory = root / split
        directory.mkdir()
        cases = []
        for side in ("front", "back"):
            for mixed in (False, True):
                group = f"{split}-{side}-{'mixed' if mixed else 'latin'}"
                number = "".join(str(rng.randrange(10)) for _ in range(6))
                if side == "front":
                    digits = "000" + number
                    remainder = sum(int(digits[i]) * (10 - i) for i in range(9)) % 11
                    identifier = digits + str(remainder if remainder < 2 else 11 - remainder)
                    raw = {
                        "owner_name": "TEST PERSON " + ("ALPHA" if split == "development" else "BETA"),
                        "national_id": identifier, "vin": "ZZZAB23C4DE" + number,
                        "plate": f"{rng.randrange(12,89)} ب {rng.randrange(123,987)} {rng.randrange(12,89)}",
                    }
                else:
                    raw = {"usage": "سواری" if mixed else "PERSONAL",
                           "system": "آزمایشی" if mixed else "DEMO",
                           "type": "آزمایشی A" if mixed else "TYPE-A",
                           "model_year": str(rng.randrange(1380, 1405)), "capacity": str(rng.randrange(2, 8)),
                           "fuel_type": "بنزین" if mixed else "PETROL", "color": "سفید" if mixed else "WHITE",
                           "engine_number": "EN" + number, "chassis_number": "CH" + number,
                           "body_number": "BD" + number, "serial_number": "SR" + number}
                fields = {}
                for key, canonical in raw.items():
                    display = canonical
                    if mixed and key in {"national_id", "plate", "model_year"}:
                        display = display.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
                    if mixed and key == "capacity":
                        display = display.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
                    fields[key] = {"raw": display, "canonical": canonical}
                captures = ("clean", "perspective") if split == "development" else (
                    "clean", "rotate90", "perspective", "low_quality", "unsupported")
                for capture in captures:
                    case = {"id": group + "-" + capture, "groupId": group, "side": side,
                            "templateId": f"synthetic-{side}-v1", "capture": capture, "fields": fields}
                    image, annotation = render_case(case, registry, font)
                    path = directory / (case["id"] + ".png")
                    path.write_bytes(image)
                    annotation["image"] = path.name
                    annotation["expectedTemplateOutcome"] = "reject" if capture == "unsupported" else "match"
                    cases.append(annotation)
        dataset = {"datasetVersion": f"synthetic-recognition-{split}/1",
                   "annotationGuideVersion": "synthetic-visible-text/1",
                   "scope": "synthetic_only_not_real_card_accuracy", "split": split,
                   "generationSeed": seed, "cases": cases}
        (directory / "annotations.json").write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    frozen = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in root.rglob("*") if p.is_file()}
    (root / "freeze.json").write_text(json.dumps({
        "baselineCommit": "37f2bf908acd84515cd8481cb856482e37f215bb",
        "protocol": "Holdout OCR outputs not inspected until implementation/profile freeze; same synthetic layout/font, not real-card generalization.",
        "files": frozen}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True)
    parser.add_argument("--output", default="tests/fixtures/recognition_v2")
    args = parser.parse_args()
    build(args.output, args.font)
