"""Versioned extraction snapshot; accepted business values are never inferred."""
import time

from .errors import ServiceError
from .extraction import extract_side
from .imaging import preprocess
from .normalization import VERSION as NORMALIZATION_VERSION
from .templates import TemplateRegistry
from .validation import FIELDS, check


def process(images, recognizer, registry=None, extraction_budget=45):
    registry = registry or TemplateRegistry()
    deadline = time.monotonic() + extraction_budget
    # Validate all submitted images before starting recognition.
    prepared = {side: preprocess(data, media) for side, (data, media) in images.items()}
    results = {}
    for side, (image, metadata) in prepared.items():
        try:
            recognition = recognizer.recognize(image)
        except ServiceError as exc:
            if len(prepared) == 1:
                raise
            results[side] = {"status": "failed", "image": metadata, "error": exc.code}
        else:
            results[side] = {"status": "processed", "image": metadata, "recognition": recognition}
    if not any(item["status"] == "processed" for item in results.values()):
        raise ServiceError("recognition_failed", 502)
    observations, document_checks = {}, []
    for submitted_side, result in results.items():
        if result["status"] != "processed":
            continue
        try:
            detection, fields, checks = extract_side(
                prepared[submitted_side][0], result["recognition"], recognizer,
                registry, submitted_side, deadline)
        except ServiceError as exc:
            detection, fields, checks = {"status": "failed", "reason": exc.code}, {}, []
        result["template"] = detection
        result["image"]["detectedSide"] = detection.get("detectedSide")
        if detection.get("detectedSide") and detection["detectedSide"] != submitted_side:
            result["warnings"] = ["submitted_side_differs_from_detected_side"]
        document_checks.extend(checks)
        for key, observation in fields.items():
            observations.setdefault(key, []).append(observation)
    fields, cross_checks = {}, []
    for side, keys in FIELDS.items():
        available = any(item.get("image", {}).get("detectedSide") == side or
                        (submitted == side and not item.get("image", {}).get("detectedSide"))
                        for submitted, item in results.items())
        for key in keys:
            items = observations.get(key, [])
            if items:
                field = {**items[0], "expectedSide": side, "observations": items}
                if len(items) > 1:
                    values = [item["normalizedCandidate"] for item in items]
                    outcome = "indeterminate" if None in values else "pass" if len(set(values)) == 1 else "fail"
                    cross_checks.append(check("repeated_field_consistency", outcome, "cross_document",
                                              field=key, submittedSides=[item["source"]["submittedSide"] for item in items]))
                    for observation in items:
                        observation.update(status="uncertain", acceptedValue=None,
                                           valueState="unverified_candidate", acceptanceScope=None,
                                           reviewStatus="needs_review")
                        observation["reviewReasons"] = sorted(set(observation["reviewReasons"] + [
                            "cross_side_conflict" if outcome == "fail" else "multiple_observations_require_review"]))
                    # Preserve every observation. Equality does not turn two
                    # unverified transcriptions into registry verification.
                    field.update(status="uncertain", acceptedValue=None, valueState="unverified_candidate",
                                 reviewStatus="needs_review", acceptanceScope=None)
                    field["reviewReasons"] = sorted(set(field["reviewReasons"] + [
                        "cross_side_conflict" if outcome == "fail" else "multiple_observations_require_review"]))
                fields[key] = field
            else:
                fields[key] = {
                    "expectedSide": side, "status": "uncertain" if available else "not_submitted",
                    "rawText": None, "normalizedCandidate": None, "acceptedValue": None,
                    "valueState": "unavailable", "reviewStatus": "needs_review" if available else "not_required",
                    "reviewReasons": ["supported_template_or_field_unavailable"] if available else ["side_not_submitted"],
                    "assignment": {"status": "not_attempted", "calibratedConfidence": None},
                    "validation": {"status": "not_run", "authoritativeVerification": "not_run"},
                    "candidates": [], "observations": [],
                }
    matched = [item["template"] for item in results.values()
               if item.get("template", {}).get("status") == "matched"]
    if matched and not cross_checks:
        cross_checks.append(check("repeated_field_consistency", "not_run", "cross_document",
                                  reason="no_supported_repeated_fields",
                                  vinChassisEquivalence="not_assumed"))
    return {
        "schemaVersion": "vehicle-card/1",
        "pipelineVersion": "local-slice/2",
        "templateVersion": ",".join(sorted({item["id"] + "@" + item["version"] for item in matched})) or None,
        "normalizationVersion": NORMALIZATION_VERSION,
        "status": "needs_review",
        "sides": results,
        "fields": fields,
        "acceptedFields": {key: field["acceptedValue"] for key, field in fields.items()
                           if field["acceptedValue"] is not None},
        "crossChecks": cross_checks,
        "documentChecks": document_checks,
        "reviewSummary": {"requiredFields": [key for key, field in fields.items()
                                             if field["reviewStatus"] == "needs_review"],
                          "policyVersion": "conservative-review/1"},
        "extractionScope": ("synthetic_only" if matched and all(t["kind"] == "synthetic" for t in matched)
                            else "registered_real_review_only" if matched else "unmatched"),
    }
