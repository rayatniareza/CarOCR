"""Reproducible field metrics; synthetic success is not real-card accuracy."""
import argparse
import json
import math
import os
from pathlib import Path

from .ocr import Tesseract
from .pipeline import process
from .store import Store
from .templates import TemplateRegistry

VERSION = "field-evaluation/1"


def distance(expected, actual):
    row = list(range(len(actual) + 1))
    for i, a in enumerate(expected, 1):
        next_row = [i]
        for j, b in enumerate(actual, 1):
            next_row.append(min(next_row[-1] + 1, row[j] + 1, row[j - 1] + (a != b)))
        row = next_row
    return row[-1]


def rate(numerator, denominator):
    result = {"numerator": numerator, "denominator": denominator,
              "value": numerator / denominator if denominator else None}
    if denominator:
        z = 1.96
        p = numerator / denominator
        divisor = 1 + z * z / denominator
        center = (p + z * z / (2 * denominator)) / divisor
        radius = z * math.sqrt(p * (1 - p) / denominator + z * z / (4 * denominator**2)) / divisor
        result["wilson95"] = [max(0, center - radius), min(1, center + radius)]
    else:
        result["wilson95"] = None
    return result


def score_pairs(pairs, scope):
    """pairs: (ground-truth case, immutable processing snapshot)."""
    rows = []
    for case, snapshot in pairs:
        for key, annotation in case["fields"].items():
            field = snapshot["fields"][key]
            expected = annotation.get("canonical")
            candidate = field.get("normalizedCandidate")
            accepted = field.get("acceptedValue")
            rows.append({"caseId": case["id"], "groupId": case["groupId"], "field": key,
                         "side": case["side"], "capture": case["capture"], "expected": expected,
                         "extracted": candidate, "accepted": accepted,
                         "status": field["status"], "reviewStatus": field.get("reviewStatus"),
                         "assignmentStatus": field.get("assignment", {}).get("status", "not_attempted"),
                         "validationStatus": field["validation"]["status"],
                         "scorable": annotation.get("visibility", "legible") in {"legible", "absent"},
                         "reviewReasons": field.get("reviewReasons", []),
                         "incorrectAccepted": accepted is not None and accepted != expected})

    def metrics(subset):
        available = [r for r in subset if r["scorable"] and r["expected"] is not None]
        extracted = [r for r in available if r["extracted"] is not None]
        assigned = [r for r in extracted if r["assignmentStatus"] == "assigned"]
        accepted = [r for r in subset if r["scorable"] and r["accepted"] is not None]
        edits = sum(distance(r["expected"], (r["extracted"] or "") if r["assignmentStatus"] == "assigned" else "")
                    for r in available)
        characters = sum(len(r["expected"]) for r in available)
        scored = [r for r in subset if r["scorable"]]
        absent = [r for r in scored if r["expected"] is None]
        return {
            "exactMatch": rate(sum(r["expected"] == r["extracted"] and r["assignmentStatus"] == "assigned"
                                   for r in available), len(available)),
            "candidateExactMatch": rate(sum(r["expected"] == r["extracted"] for r in available), len(available)),
            "characterErrorRate": {"edits": edits, "referenceCharacters": characters,
                                   "value": edits / characters if characters else None},
            "extractionCoverage": rate(len(assigned), len(available)),
            "candidateCoverage": rate(len(extracted), len(available)),
            "acceptedCoverage": rate(sum(r["accepted"] is not None for r in available), len(available)),
            "validationPassRate": rate(sum(r["validationStatus"] == "pass" for r in extracted), len(extracted)),
            "falseAcceptanceRate": rate(sum(r["incorrectAccepted"] for r in accepted), len(accepted)),
            "acceptedFieldPrecision": rate(sum(r["accepted"] == r["expected"] for r in accepted), len(accepted)),
            "manualReviewRate": rate(sum(r["reviewStatus"] == "needs_review" for r in scored), len(scored)),
            "absentFalseExtractionRate": rate(sum(r["extracted"] is not None for r in absent), len(absent)),
            "counts": {"scorable": len(scored), "unscorable": len(subset) - len(scored),
                       "acceptedUnscorable": sum(r["accepted"] is not None and not r["scorable"] for r in subset),
                       "acceptedCorrect": sum(r["accepted"] == r["expected"] for r in accepted),
                       "acceptedIncorrect": sum(r["incorrectAccepted"] for r in accepted),
                       "correctUnacceptedCandidates": sum(r["extracted"] == r["expected"] and
                                                         r["accepted"] is None for r in available),
                       "incorrectUnacceptedCandidates": sum(r["extracted"] != r["expected"] and
                                                           r["accepted"] is None for r in available)},
        }

    return {"evaluationVersion": VERSION, "scope": scope, "metrics": metrics(rows),
            "perField": {key: metrics([r for r in rows if r["field"] == key]) for key in sorted({r["field"] for r in rows})},
            "perCapture": {key: metrics([r for r in rows if r["capture"] == key]) for key in sorted({r["capture"] for r in rows})},
            "groupCount": len({r["groupId"] for r in rows}), "rows": rows,
            "limitations": ["Development fixtures are not a held-out real-card benchmark",
                            "Repeated captures of a group are dependent; Wilson intervals are descriptive only",
                            "Zero accepted outputs yields undefined false acceptance, not 0%",
                            "No authoritative verification or confidence calibration"]}


def evaluate_dataset(dataset, directory, recognizer, registry):
    before, after, snapshots = [], [], []
    for case in dataset["cases"]:
        image = (Path(directory) / case["image"]).read_bytes()
        submitted = case.get("submittedSide", case["side"])
        media = "image/png" if image.startswith(b"\x89PNG") else "image/jpeg"
        images = {submitted: (image, media)}
        baseline = process(images, recognizer)
        result = process(images, recognizer, registry)
        before.append((case, baseline))
        after.append((case, result))
        snapshots.append({"caseId": case["id"], "snapshot": result})
    return {"datasetVersion": dataset["datasetVersion"], "annotationGuideVersion": dataset["annotationGuideVersion"],
            "scope": dataset["scope"], "split": dataset["split"], "registryDigest": registry.digest,
            "engineVersion": recognizer.version, "modelVersions": recognizer.model_versions,
            "before": score_pairs(before, dataset["scope"]), "after": score_pairs(after, dataset["scope"]),
            "snapshots": snapshots}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, help="Local annotation manifest; images relative to it")
    parser.add_argument("--templates", required=True)
    parser.add_argument("--tesseract", help="Trusted local executable; overrides TESSERACT_CMD / PATH")
    parser.add_argument("--tessdata")
    parser.add_argument("--output-dir", required=True, help="New/private result directory; sensitive if real samples")
    args = parser.parse_args()
    os.umask(0o077)
    dataset_path = Path(args.dataset)
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    if dataset.get("scope") not in {"synthetic_only_not_real_card_accuracy", "approved_local_samples"}:
        raise ValueError("Dataset must declare an evaluation scope")
    if dataset["scope"] == "approved_local_samples" and not dataset.get("approvedReference"):
        raise ValueError("Real datasets require explicit approved-reference provenance")
    for case in dataset["cases"]:
        # Never turn annotations into arbitrary local-file discovery.
        image_path = Path(case["image"])
        if image_path.is_absolute() or ".." in image_path.parts:
            raise ValueError("Dataset image paths must be local relative paths")
        (dataset_path.parent / image_path).resolve().relative_to(dataset_path.parent.resolve())
    registry = TemplateRegistry(args.templates)
    engine = Tesseract(args.tesseract, args.tessdata)
    store = Store(args.output_dir)
    output = store.path.parent / "evaluation.json"
    if output.exists():
        raise ValueError("Refusing to overwrite an evaluation")
    report = evaluate_dataset(dataset, dataset_path.parent, engine, registry)
    with output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({"scope": report["scope"], "metrics": report["after"]["metrics"]}))


if __name__ == "__main__":
    main()
