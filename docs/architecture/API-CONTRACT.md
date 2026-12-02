# Proposed API and review contract

**Status:** Candidate baseline for approval; conceptual only, not implemented. Paths, wire encoding, auth scheme, upload strategy, retention, and sync/async behavior remain design decisions.

Local prototype checkpoint: POST/GET/DELETE, JSON/multipart intake, immutable
snapshots and opt-in synthetic field extraction are implemented. The executable
contract is `/openapi.json`; its additive field semantics and remaining blockers
are described in [`../quality/VALIDATED-FIELD-EXTRACTION.md`](../quality/VALIDATED-FIELD-EXTRACTION.md).
This does not implement the broader review-event APIs proposed below.

## Core resource model

- **Submission:** opaque ID, owner/tenant scope, client reference, submitted sides, job status and timestamps.
- **Image asset:** opaque ID, side, private object reference, checksum, media metadata, quality findings, transformation lineage and lifecycle state.
- **Processing run:** immutable run ID and pipeline/template/schema/OCR/preprocessing/normalization versions, outcome and timestamps.
- **Extraction snapshot:** immutable machine output for one run. Includes raw OCR, field observations, validation findings, and any separate barcode outputs.
- **Field observation:** stable field key, side/location, raw text, normalized candidate, confidence dimensions, validation findings and status.
- **Review event:** append-only human action targeting a field observation; actor, action, timestamp, reason/comment policy, expected version and optional replacement value/status.
- **Effective field view:** derived current answer and review state, linked to its origin (machine observation or review event); not the authoritative history.
- **Audit event:** access, export, deletion, permission and administrative actions; do not put sensitive values in routine logs.

Never modify a prior extraction snapshot or OCR text when a review occurs. Reprocessing creates a new run/snapshot. Historical runs retain the schema/template used; new definitions do not silently reinterpret prior output.

## Confidence and validation dimensions

Do not expose one opaque blended `confidence`.

1. **Image quality:** per-image/per-region measurements and findings (e.g., blur, glare, exposure, crop, occlusion, resolution, perspective); each includes metric/method version, value or unavailable, status, optional measurement confidence and recapture guidance. This is not text confidence.
2. **Text recognition:** `rawText` plus exact engine raw score and score semantics/scale, engine/model/version, geometry; separately nullable calibrated recognition confidence with calibration dataset/method/version and applicable field/script scope.
3. **Field extraction:** candidate-to-field assignment evidence/status and separately nullable calibrated extraction confidence; includes template/label match and competing candidate references. A legible string may be assigned to the wrong field.
4. **Validation:** categorical checks (`pass`, `fail`, `not_run`, `indeterminate`) with rule ID/version, evidence and severity. Validation status is not a probability and is not proof of truth.

Do not calculate an overall field probability unless a specified model is independently calibrated and approved. Do not replace raw OCR because a format or cross-side check fails. Recognition/extraction confidence should be `null` when unsupported, not fabricated as zero or 100%.

## Status vocabularies

Keep submission/run lifecycle separate from field, quality, and review statuses.

- **Field availability/recognition:** `not_submitted`, `not_present`, `unreadable`, `occluded`, `uncertain`, `recognized`, `not_applicable`; `needs_review` may be a derived workflow status. Exact state machine requires approval.
- **Quality disposition:** proposed `acceptable`, `review`, `recapture`, `not_assessed`; per-check status and measurement retained.
- **Review:** proposed `unreviewed`, `accepted`, `corrected`, `marked_unreadable`, `needs_follow_up`, `rejected`; “accepted” means reviewer-confirmed transcription only, not legal/ownership verification.

## Review API requirements

Illustrative operations; exact route style is TBD.

- Create/submit a one- or two-side submission; require idempotency behavior.
- Retrieve submission lifecycle and available result.
- Retrieve immutable run/snapshot by run ID.
- Retrieve effective field view and field-level version.
- Append a review event for an authorized target field: confirm/accept machine candidate, replace effective value, or mark unreadable/not applicable/needs follow-up. Whether raw text or normalized form can be edited is unresolved; recommendation is never edit raw machine text.
- Retrieve authorized, paginated review history.
- Optionally request reprocessing as a new run; do not alter older snapshots.

Each review mutation carries actor identity from authenticated context, action, target observation/run, timestamp (server-assigned), reason code and optional comment policy, replacement value/status when applicable, and `expectedFieldVersion` (or equivalent precondition). Compare-and-append atomically; stale edits return conflict/current version. Distinct-field concurrent reviews may proceed if policy allows. Access to images/crops and review history is object-authorized and audited. Corrections are stored separately from OCR.

## Candidate endpoints (not final)

- `POST /v1/vehicle-cards` — create submission / initiate upload.
- `GET /v1/vehicle-cards/{id}` — lifecycle and summary.
- `GET /v1/vehicle-cards/{id}/runs/{runId}` — immutable extraction snapshot.
- `GET /v1/vehicle-cards/{id}/effective-fields` — current effective view.
- `POST /v1/vehicle-cards/{id}/review-events` — append review action.
- `GET /v1/vehicle-cards/{id}/review-events` — authorized history.
- Optional reprocess, callbacks, and short-lived image/crop access require separate approval.

## Idempotency, access, and privacy

Scope idempotency keys to tenant/owner and operation; define expiry, request fingerprint and behavior on mismatched reuse. Queue retries do not duplicate review effects. Reprocessing creates a new run. Authenticate/authorize every object/action; use private storage and opaque identifiers; do not expose storage keys. Define role separation, audit retention, deletion behavior (including derived assets/backups), and whether audit records may be retained after data deletion before production.

Do not place identifiers in logs, errors, object names, or telemetry. Never echo raw OCR or review values in generic errors.

## Unresolved choices

Reviewer roles/UI, mandatory reason policy, acceptance semantics, reprocess permissions, field-level concurrency, history retention/deletion, schema evolution, upload mechanism, endpoint naming, event delivery, and execution mode require approval.
