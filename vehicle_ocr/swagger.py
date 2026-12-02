"""OpenAPI contract and locally served Swagger UI assets."""
import json
from pathlib import Path

API_PATH = "/v1/vehicle-cards"
IMAGE_DESCRIPTION = "Choose one JPEG or PNG image (up to 5 MiB). Leave this input empty if not submitting this side."
ASSETS = {
    "/docs/swagger-ui.css": ("swagger-ui.css", "text/css; charset=utf-8"),
    "/docs/swagger-ui-bundle.js": ("swagger-ui-bundle.js", "text/javascript; charset=utf-8"),
}
HTML = b"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vehicle Card OCR API</title>
<link rel="stylesheet" href="/docs/swagger-ui.css">
<script defer src="/docs/swagger-ui-bundle.js"></script>
<script defer src="/docs/init.js"></script></head>
<body><div id="swagger-ui"></div></body></html>
"""
INIT = b"""const root = document.getElementById('swagger-ui');
new MutationObserver(function () {
  root.querySelectorAll('input[type="file"]:not([accept])').forEach(function (input) {
    input.accept = 'image/jpeg,image/png,.jpg,.jpeg,.png';
  });
}).observe(root, {childList: true, subtree: true});
window.SwaggerUIBundle({
  url: '/openapi.json', dom_id: '#swagger-ui',
  persistAuthorization: false, validatorUrl: null,
  supportedSubmitMethods: ['get', 'post', 'delete'],
  presets: [window.SwaggerUIBundle.presets.apis]
});
"""


def ref(name):
    return {"$ref": f"#/components/schemas/{name}"}


def object_schema(**properties):
    return {"type": "object", "properties": properties}


STRING = {"type": "string"}
NULLABLE_CONFIDENCE = {"type": "number", "nullable": True,
                       "description": "Null when calibrated confidence is unavailable."}
SIDE = object_schema(
    status=STRING,
    recognition=ref("Recognition"),
    template={"type": "object", "description": "Template match/abstention, actual side and transform provenance."},
    image=object_schema(version=STRING, decoderVersion=STRING, format=STRING,
                        sourceSize={"type": "array", "items": {"type": "integer"}},
                        size={"type": "array", "items": {"type": "integer"}},
                        coordinateFrame=STRING, exifOrientation={"type": "integer", "nullable": True},
                        detectedSide={"type": "string", "nullable": True}, quality={"type": "object"}),
    error=STRING,
)
UPLOAD = object_schema(contentType={"type": "string", "enum": ["image/jpeg", "image/png"]},
                       data={"type": "string", "format": "byte"})
UPLOAD["required"] = ["contentType", "data"]
FILE = {"type": "string", "format": "binary", "description": IMAGE_DESCRIPTION}
MULTIPART = {
    "schema": {
        **object_schema(front=FILE, back=FILE),
        "minProperties": 1, "additionalProperties": False,
        "description": "Select front, back, or both. At least one actual file is required.",
    },
}


def response(description, schema):
    return {"description": description, "content": {"application/json": {"schema": schema}}}


def errors(**statuses):
    return {status.removeprefix("http"): response(description, ref("Error"))
            for status, description in statuses.items()}


OPENAPI = {
    "openapi": "3.0.3",
    "info": {"title": "Vehicle Card OCR", "version": "1.0",
             "description": "Local assistive OCR. Results are not identity or ownership verification."},
    "security": [{"bearerAuth": []}],
    "paths": {
        API_PATH: {
            "post": {
                "summary": "Process a front image, back image, or both",
                "operationId": "processVehicleCard",
                "requestBody": {
                    "required": True,
                    "content": {
                        "multipart/form-data": MULTIPART,
                        "application/json": {"schema": {
                            **object_schema(front=UPLOAD, back=UPLOAD),
                            "minProperties": 1, "additionalProperties": False,
                        }},
                    },
                },
                "responses": {
                    "201": response("Saved processing snapshot. Inspect each side for its outcome.", ref("Snapshot")),
                    **errors(http400="No file, duplicate side, or malformed submission.",
                             http401="Missing or invalid bearer token.", http403="Invalid host or origin.",
                             http408="Request timed out.", http413="Image or request exceeds limits.",
                             http415="File must be JPEG or PNG, and match its declared type when specified.",
                             http422="Image could not be decoded.", http502="Recognition failed.",
                             http503="OCR or storage unavailable.", http504="Image processing or OCR timed out."),
                },
            },
        },
        API_PATH + "/{documentId}": {
            "parameters": [{"in": "path", "name": "documentId", "required": True,
                            "schema": {"type": "string", "pattern": "^[a-f0-9]{32}$"}}],
            "get": {"summary": "Read an existing snapshot",
                    "responses": {"200": response("Saved snapshot.", ref("Snapshot")),
                                  **errors(http401="Authentication required.", http404="Snapshot not found.")}},
            "delete": {"summary": "Delete an existing snapshot",
                       "responses": {"200": response("Deleted.", object_schema(deleted={"type": "boolean"})),
                                     **errors(http401="Authentication required.", http404="Snapshot not found.")}},
        },
    },
    "components": {
        "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer"}},
        "schemas": {
            "Error": {**object_schema(error=STRING), "required": ["error"]},
            "Recognition": object_schema(
                engine=STRING, engineVersion=STRING, modelVersion={"type": "object"},
                languages={"type": "array", "items": STRING}, settings={"type": "object"},
                rawScoreScale=STRING, rawText=STRING, rawTsv=STRING,
                calibratedConfidence=NULLABLE_CONFIDENCE,
                tokens={"type": "array", "items": object_schema(
                    text=STRING, box={"type": "array", "items": {"type": "integer"}},
                    rawScore={"type": "number"}, lineId=STRING)},
            ),
            "Field": object_schema(
                expectedSide=STRING, status=STRING, rawText={"type": "string", "nullable": True},
                normalizedCandidate={"type": "string", "nullable": True,
                                      "description": "Unverified canonical candidate, never an accepted business value by itself."},
                acceptedValue={"type": "string", "nullable": True,
                               "description": "Non-null only under the explicit acceptance policy. Current auto-accept is synthetic-only."},
                valueState={"type": "string", "enum": ["accepted", "unverified_candidate", "invalid", "unavailable"]},
                reviewStatus=STRING, reviewReasons={"type": "array", "items": STRING},
                acceptanceScope={"type": "string", "nullable": True},
                source={"type": "object"}, normalization={"type": "object", "nullable": True},
                structuredCandidate={"type": "object", "nullable": True},
                candidates={"type": "array", "items": {"type": "object"}},
                observations={"type": "array", "items": {"type": "object"}},
                assignment=object_schema(status=STRING, calibratedConfidence=NULLABLE_CONFIDENCE),
                validation=object_schema(status=STRING, version=STRING, authoritativeVerification=STRING,
                                         checks={"type": "array", "items": {"type": "object"}}),
            ),
            "Snapshot": {
                **object_schema(
                    documentId=STRING, createdAt={"type": "string", "format": "date-time"},
                    status=STRING, schemaVersion=STRING, pipelineVersion=STRING,
                    templateVersion={"type": "string", "nullable": True},
                    normalizationVersion={"type": "string", "nullable": True},
                    sides=object_schema(front=SIDE, back=SIDE),
                    fields={"type": "object", "additionalProperties": ref("Field")},
                    acceptedFields={"type": "object", "additionalProperties": STRING},
                    extractionScope=STRING, reviewSummary={"type": "object"},
                    documentChecks={"type": "array", "items": {"type": "object"}},
                    crossChecks={"type": "array", "items": {"type": "object"}},
                ),
                "required": ["documentId", "status", "sides", "fields", "schemaVersion"],
            },
        },
    },
}
OPENAPI_BYTES = json.dumps(OPENAPI).encode()


def find_assets(explicit=None):
    directory = Path(explicit) if explicit else Path(__file__).resolve().parent / "node_modules/swagger-ui-dist"
    return directory if all((directory / name).is_file() for name, _ in ASSETS.values()) else None
