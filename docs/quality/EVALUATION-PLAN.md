# OCR Evaluation Plan

## Dataset governance and coverage
Use only samples with documented permission for the intended development/evaluation and annotation purpose; approve vendor/cloud processing separately. Resolve jurisdiction, consent/notice, withdrawal, retention/deletion and training reuse with qualified reviewers. Store originals and labels in approved restricted storage outside Git; repository fixtures must be synthetic or irreversibly redacted. Minimize retained metadata and identifiers. The two supplied images are a smoke-test sample only and are not sufficient for model selection or performance claims.

Cover distinct physical cards/vehicles, card generations, both sides, front-only/back-only/paired workflows, scripts/digit forms, capture devices, quality conditions, and legibility states. Include difficult real captures. Set sample counts based on cohort availability and desired confidence-interval precision; no count is prescribed here.

Use a versioned annotation guide and a JSONL-equivalent restricted record per image/submission side, containing:
- dataset/guide version, pseudonymous physical-card group ID, image/submission IDs and protected image reference
- side (`front|back|unknown`), card boundary polygon, coordinate frame, field boxes/polygons and optional text-line geometry
- layout/template generation or `unmatched`
- capture metadata only as approved (dimensions, format, orientation handling, condition tags); exclude unnecessary GPS/device identifiers
- quality-defect regions/tags separate from OCR labels
- field key, exact visible transcription in displayed script, safe normalized candidate plus rule version (when applicable), and explicit `legible|partially_legible|ambiguous|unreadable|absent|occluded|not_applicable|not_scored` status
- annotator uncertainty, independent annotation/adjudication state and restricted rationale for disagreement

Never guess illegible values. Preserve raw transcription and canonical value separately. Mark unresolved cases unscorable and report their frequency.

Independently double-annotate critical identifiers and adjudicate disagreements against restricted source evidence. Limit and audit annotation access.

## Split strategy
Deduplicate/group by physical card/document identity; keep front/back pairs, repeated captures, burst shots, near duplicates, re-encodes, derived crops and perturbations of one card in the same partition. Use metadata, perceptual matching and manual borderline review rather than exact hashes alone. Create train, validation/calibration, and frozen test partitions with group-stratification by generation/side/condition where cohort size allows. Determine split proportions and counts before comparison based on cohort and precision needs; do not prescribe arbitrary ratios. Keep a separate robustness set where feasible. Freeze test access; tune/calibrate only on train/validation, never final test.

## Metrics
- Side classification accuracy
- Card detection / quadrilateral localization success
- Field localization recall/precision
- Character error rate for free text
- Exact-match accuracy per field
- VIN/plate/engine/chassis/serial exact-match accuracy
- Full-document exact-match rate
- Coverage and abstention rate
- Human correction rate and review time
- Latency and resource use per image/document
- Calibration/error-coverage and harmful confident error / false-accept rate among auto-accepted critical identifiers

Always report sample counts and confidence intervals. Report by field, side, image-quality bucket and template generation.

## Critical identifier policy
For VIN, plate, engine number, chassis number and serial number, exact-match accuracy and false-accept rate matter more than a permissive fuzzy score. A failed validation must not be silently auto-corrected.

## Robustness matrix
Test blur, glare, shadows, low/high exposure, perspective, rotation, partial crop, low resolution, JPEG artifacts, occlusion, folds/scratches, mixed scripts, Persian/Arabic-Indic digits, and card layout changes.

## Release gates
Set all numerical thresholds only after baseline measurement and business-risk/capacity review. Require:
- no critical identifier auto-accept below approved threshold
- traceable provenance for every field
- deterministic regression suite
- documented fallback/review path
- privacy/security sign-off
