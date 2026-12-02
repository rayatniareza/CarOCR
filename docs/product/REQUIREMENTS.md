# Product requirements — proposed for approval

**Status:** Refined candidate baseline; awaits explicit final approval and is not an implementation authorization.

## Purpose and users

Provide an API-oriented capability for downstream applications to obtain reviewable candidate data from Iranian vehicle-card front and/or back images. Candidate actors: upload operator, integrating system, reviewer, administrator. The product is not a registry, ownership check, legal determination, or authenticity service.

## Required MVP capabilities (not per-field mandatory requirements)

1. Accept front-only, back-only, or paired submissions; at least one side is required. Missing-side fields must be represented as unavailable/not submitted, not inferred.
2. Validate supported file content and resource bounds; return safe failure reasons.
3. Report side/orientation and card-detection status independently from OCR success. Unknown is permitted.
4. Assess image/card/text-region quality and return actionable recapture guidance; numeric thresholds await evaluation.
5. Extract only visibly supported provisional catalog fields using versioned layout hypotheses; unknown layouts must not be forced into a template. No field is currently declared universally required in every response.
6. Preserve immutable raw OCR text and source script. Store normalized candidate separately and only for approved safe transformations.
7. Keep image quality, text recognition, field extraction, and validation as distinct dimensions. Field output includes status, source side/location, engine/model and processing provenance, raw engine score with scale, separate calibrated recognition/extraction confidence only when supported, and validation findings.
8. Distinguish absent, not submitted, unreadable, occluded, uncertain, not applicable and needs review.
9. For paired inputs, report discrepancies without overwriting either side. Compare VIN/chassis only after domain confirmation.
10. Use immutable extraction snapshots and append-only review events; corrections are separately stored, attributable events and an effective field view, never edits to OCR evidence.
11. Keep QR/barcode decoding optional and separate from OCR; no payload is trusted or merged without approved format/integrity rules.
12. Version schema, pipeline, template, OCR model, preprocessing and normalization.

## Deferred functionality

Engine/model selection, numeric quality/confidence/review thresholds, required fields per consumer, authoritative field semantics and identifier rules await M1/domain review. Production review UI may be supplied by an integrator. Hosting/provider, storage, database/queue/framework, sync/async, bulk processing, webhooks, QR/barcode decoding, custom training and automatic learning from corrections require later decisions.

## Out of scope

Official registry integration, ownership/authenticity/legal verification, automated decisions based solely on OCR, trusted QR interpretation, inferred personal/vehicle values, production mobile/case-management UI, and third-party processing without explicit authorization.

## Non-functional and safety requirements

- No confident guess: uncertainty causes abstention or review, never silent correction.
- Data minimization, private storage, access control, encryption, log redaction, explicit retention/deletion and backup lifecycle are prerequisites to production.
- Isolate untrusted image decoding and bound resource use.
- OCR adapters and preprocessing must be replaceable/versioned.
- Numerical accuracy, latency, availability and cost targets are not set without stakeholder approval and measurement.

## Acceptance direction

See `docs/quality/ACCEPTANCE-CRITERIA.md` and `docs/discovery/APPROVED-BASELINE-CANDIDATE.md`. They define evidence and release gates, not measured results or approved numerical thresholds. The M1–M5 roadmap is a proposal only; execution requires separate approval.
