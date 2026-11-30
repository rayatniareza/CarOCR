"""Assemble versioned machine evidence without assigning uncertain spans."""
from .errors import ServiceError
from .imaging import preprocess

FIELDS = {
    "front": ("owner_name", "national_id", "vin", "plate"),
    "back": ("usage", "system", "type", "model_year", "capacity", "fuel_type",
             "color", "engine_number", "chassis_number", "body_number", "serial_number"),
}


def process(images, recognizer):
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
    return {
        "schemaVersion": "vehicle-card/1",
        "pipelineVersion": "local-slice/1",
        "templateVersion": None,
        "normalizationVersion": None,
        "status": "needs_review",
        "sides": results,
        "fields": {
            key: {
                "expectedSide": side,
                "status": ("not_submitted" if side not in prepared else "uncertain"),
                "rawText": None, "normalizedCandidate": None,
                "assignment": {"status": "not_attempted", "calibratedConfidence": None},
                "validation": {"status": "not_run"},
            }
            for side, keys in FIELDS.items() for key in keys
        },
        "crossChecks": [],
    }
