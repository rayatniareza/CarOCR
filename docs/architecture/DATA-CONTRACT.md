# Proposed Data Contract (conceptual)

This is a discussion contract, not a finalized implementation schema. Refined review requirements are in `API-CONTRACT.md`; the consolidated candidate baseline is in `../discovery/APPROVED-BASELINE-CANDIDATE.md`.

Implementation checkpoint: the local `vehicle-card/1` snapshot now has additive
candidate/evidence/normalization/validation, nullable `acceptedValue`, separate
review reasons and synthetic-only acceptance. See
[`../quality/VALIDATED-FIELD-EXTRACTION.md`](../quality/VALIDATED-FIELD-EXTRACTION.md).
The broader review-event/effective-view resources below are still conceptual.

## Processing request
- `requestId`
- `frontImage` (optional upload reference)
- `backImage` (optional upload reference)
- `clientReference` (optional opaque caller reference)
- `schemaVersion`

At least one side must be present. A paired request is preferred when available.

## Processing result
- `documentId`
- `status`: `queued | processing | needs_review | completed | failed`
- `receivedAt`, `completedAt`
- `detectedSides[]`
- `imageQuality[]`
- `fields` map keyed by stable field key
- `crossChecks[]`
- `warnings[]`
- `engineMetadata`
- `templateVersion`
- `schemaVersion`

## Field observation (immutable per run)
- `fieldKey`, `status`
- immutable `rawText`
- nullable `normalizedCandidate` and normalization version
- source side, location/bounding box and coordinate frame
- raw engine score and documented scale, engine/model/version
- nullable calibrated recognition confidence, calibration provenance/version
- field-assignment evidence/status and nullable calibrated extraction confidence
- `validationChecks[]`: categorical outcome, rule ID/version, severity and evidence
- candidate alternatives and review-state reference

Image quality is a separate image/region object. Do not combine it with text-recognition or field-assignment confidence by default. A reviewer correction is not a mutation of this observation.

## Review event and effective field view

Append an authorized, timestamped review event targeting an immutable observation. Record actor, action, reason policy, expected field version, and optional corrected value/status separately. The effective field view is derived from machine observation plus review events and identifies its origin/version. Version conflicts return a conflict rather than silently overwriting a newer review. Preserve prior runs and review history subject to approved retention/deletion rules.

## Confidence semantics
Do not treat an OCR engine's raw score as a calibrated probability. Keep four concerns separate: image quality, text recognition, field extraction/assignment, and validation status. Raw engine scores remain exact with scale metadata. Calibrated recognition/extraction confidence is nullable until calibrated on held-out representative data and records calibration scope/version. Validation is categorical (`pass | fail | not_run | indeterminate`), not a probability or proof of correctness. Do not blend dimensions into a product score without an independently calibrated and approved model.

## API outline (candidate)
- `POST /v1/vehicle-cards` — submit one or both sides
- `GET /v1/vehicle-cards/{documentId}` — retrieve processing status/result
- `GET /v1/vehicle-cards/{documentId}/runs/{runId}` — retrieve immutable extraction snapshot
- `GET /v1/vehicle-cards/{documentId}/effective-fields` — retrieve derived current values and versions
- `POST /v1/vehicle-cards/{documentId}/review-events` — append authorized review event with expected-version precondition
- `GET /v1/vehicle-cards/{documentId}/review-events` — retrieve authorized, paginated history

Exact paths, endpoint semantics, authentication, idempotency, payload limits, error model, review roles, deletion, and sync/async behavior require architecture approval. Review never mutates `rawText`; machine snapshots remain immutable and corrections are separate events.
