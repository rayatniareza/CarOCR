# Acceptance criteria and release gates — proposed

**Status:** Refined protocol proposal. No thresholds have been measured or approved; this is not implementation authorization.

## Confidence and validation acceptance

- Image quality is returned per image/region as dimension-level findings (measurement or unavailable, method/version, status and actionable reason); any summary does not erase component results.
- OCR raw text and raw engine score/scale are retained unchanged with engine/model provenance.
- Calibrated recognition confidence, if offered, is separate from raw engine score and calibrated on held-out data; unsupported values remain null.
- Field-to-key assignment evidence/status and any calibrated extraction confidence are separately reported from recognition.
- Validation is a categorical, versioned outcome (`pass`, `fail`, `not_run`, `indeterminate`), not a confidence percentage or proof of truth.
- No silent correction, forced field assignment, or validation-driven replacement; low evidence routes to abstention/review.

## Before benchmark

- Dataset is consented/authorized for defined purposes; provenance, access, retention and withdrawal controls are documented.
- Originals are restricted outside Git; fixtures are synthetic or irreversibly redacted.
- Annotation guide defines exact visible transcription, Unicode/script normalization, safe canonicalization, field boxes, side, quality condition and absent/unreadable/occluded states.
- Critical identifiers are independently double-annotated and adjudicated with history retained.
- Annotation preserves verbatim script/glyphs, field region, explicit ambiguous/unscorable states and separate quality labels; no contextual guessing.
- Dataset, annotations, engine/model, preprocessing and evaluation code are versioned/frozen.
- Splits occur by physical card/vehicle before augmentation; near-duplicate captures and all derived crops remain in one partition; final test set is frozen.

## Required measurements

Report sample counts and confidence intervals by field, side, quality bucket and card/template generation. Separate front-only, back-only and paired submissions.

- Side classification confusion matrix, including unknown.
- Card boundary/localization success under a predeclared geometric criterion.
- Field localization precision/recall.
- Exact match per field; critical identifiers additionally report false-accept rate among auto-accepted outputs.
- CER/WER for free text; never use CER as a substitute for identifier exact match.
- Full-document exact match, coverage, abstention, calibration and error/coverage trade-off.
- Human correction rate and review time.
- Latency and resource consumption.
- Robustness and abstention behavior for blur, glare, perspective, rotation, crop, low resolution, compression, exposure, shadows, occlusion, script/digit variation and template drift.

## Release gates

Release requires:

1. Approved field semantics, normalization and identifier risk policy.
2. Representative held-out benchmark and approved per-field thresholds, including critical-identifier false-accept criteria.
3. Calibrated confidence evidence; raw engine score is not treated as probability.
4. Safe abstention/review/recapture path; no silent correction from validation or cross-side match.
5. Deterministic regression suite and version traceability.
6. Upload/parser abuse tests, bounded resource behavior, authorization/object-level access and tenant isolation tests as applicable.
7. Log/telemetry redaction verification.
8. Retention, deletion including temporary objects/backups, encryption, access audit and incident response reviewed.
9. Provider/data-transfer approval if any external service is used.
10. Privacy/security sign-off and rollback plan.

Do not tune thresholds on final test data. Do not claim legal authenticity or ownership verification. Passing a benchmark only establishes measured performance under the documented evaluation conditions.

## Milestone gates

- **M1 Dataset and OCR Benchmark:** permission/provenance, annotation/split/version protocol approved; compare baselines reproducibly; report per-field error/coverage/calibration with counts/intervals. No preset accuracy target.
- **M2 Image Processing:** deterministic metadata/orientation and transform lineage; dimension-level quality and recapture reasons; unknown side/layout and unsafe geometry can abstain; report subgroup evidence. Thresholds only from representative data.
- **M3 OCR and Field Extraction:** immutable raw output; recognition distinct from extraction; normalization separate; validation cannot rewrite evidence; per-field identifier exact match/false-accept evidence reviewed.
- **M4 API and Human Review:** immutable run snapshots plus append-only corrections/effective view; authorization, stale-version conflict, idempotency, audit and deletion behavior specified and tested after implementation authorization.
- **M5 Evaluation and Production Hardening:** frozen end-to-end evaluation, upload abuse/security/privacy tests, access/log redaction, retention/deletion verification, rollback and human fallback; owners set numeric gates from baseline evidence.
