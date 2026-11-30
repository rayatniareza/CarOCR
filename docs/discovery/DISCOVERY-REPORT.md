# Task 001 — Discovery and architecture report

**Status: Original Task 001 report; refined by `APPROVED-BASELINE-CANDIDATE.md` (Task 001.1).** Read the candidate as the current consolidated proposal. Neither document authorizes implementation. Research checked 2026-11-29.

## Executive summary

Proposed MVP: an API-oriented, reviewable extraction capability accepting front-only, back-only, or paired images; checking file/image quality; classifying side independently of OCR; extracting provisional catalog fields; returning raw text, safe separate normalization, location, provenance, confidence semantics, validation findings, and abstention/review states. Paired values produce findings rather than overwrites. No registry, ownership/authenticity verification, trusted QR interpretation, automatic legal decisions, production UI, or custom model in the initial scope.

Keep the logical pipeline and interfaces engine-neutral. Benchmark PaddleOCR PP-OCRv5 Persian/Arabic-script and Latin/English routes against a documented Tesseract `fas`/`eng` baseline using a consented, identity-split dataset. The existing two sample images (one card’s two sides, per project notes) are smoke-test evidence only and cannot support accuracy claims or generalized schema assertions. Keep OCR engine, hosting, storage, stack, retention, sync/async behavior, and reviewer ownership undecided until user approval and evidence.

## Evidence labels and sample boundary

- **Observed/documented sample facts:** README says two supplied samples were inspected and excluded from the starter because they contain personal/vehicle identifiers. The sample-derived catalog records the labels on both sides, Persian digits in the model field, Latin type/model text, and vertical serial placement. The images are absent from this repository, so this report does not re-read or reproduce their values.
- **Verified external facts:** PaddleOCR PP-OCRv5 multilingual documentation lists Persian (`fa`) in its Arabic-script model language set. Tesseract’s official traineddata sources provide Persian (`fas`) and English (`eng`) data. These facts establish candidate availability, not card-specific performance. The current PaddleOCR general pipeline page does not establish Persian support for the selected PP-OCRv6 model; treat that support as unverified, not as definitively absent.
- **Assumptions/hypotheses:** API-first product, at least one side sufficient, downstream system owns or supplies review UI, human review available for uncertain critical values. These require confirmation.
- **Recommendations:** preserve original evidence and immutable OCR output; version transformations; abstain instead of guessing; defer numeric performance gates until a representative benchmark exists.
- **Not established:** universal/official card schema, legal obligations, VIN/chassis equivalence, QR/barcode meaning/authenticity, field accuracy, deployment cost, and numerical latency/quality targets.

## Product and field review

Primary candidate actors are capture/upload operators, integrating systems, human reviewers, and administrators. Main journeys: submit one or both sides; receive quality/recapture feedback; retrieve candidates; review/correct uncertainty; inspect paired-side discrepancies. In front-only/back-only submissions, other-side values are unavailable/not submitted, never inferred. OCR uncertainty, unreadability, occlusion, absence, and not-applicable are separate states.

The provisional catalog is sample-derived, not exhaustive or authoritative. Front candidates: owner name, national identifier, VIN, plate. Back candidates: usage, system, type, model/year, capacity, fuel, color, engine number, chassis number, body number, serial number; QR/barcode are optional opaque data, outside initial OCR MVP pending purpose and authorization. Semantics needing domain confirmation include “system,” “type,” “model,” “capacity,” body/serial number, national-ID label variants, plate components, and whether front VIN equals back chassis number. Do not compare or normalize identifiers beyond explicit safe rules without approval.

## OCR feasibility and recognition design

Candidate comparison (not a winner selection):

| Candidate | Evidence from official documentation | Discovery role / caveat |
|---|---|---|
| PaddleOCR PP-OCRv5 | Persian listed in Arabic-script multilingual model; English also listed | Leading Persian candidate; test separate Persian and Latin crops/routes and mixed content |
| Tesseract | `fas` and `eng` traineddata available; official data guide distinguishes model families | Reproducible baseline; availability is not evidence of card accuracy |
| PaddleOCR PP-OCRv6 | Current general pipeline identifies it as a default/current option, but selected-model Persian support is not established by the reviewed language information | Do not presume Persian compatibility; only test a specific compatible model if verified |
| Custom recognizer | No project benchmark yet | Defer until error analysis, rights, annotation quality, and held-out gains justify cost |

Use replaceable engine adapters. Keep text detection/recognition separate from field assignment, normalization, and validation. Return raw text, geometry, engine score and model/version metadata; store raw engine scores separately from calibrated recognition confidence. Also keep image quality, field assignment and categorical validation outcomes distinct; do not blend into one score by default. Confidence calibration requires held-out evidence. Validation or cross-side agreement may flag or prioritize review, never silently “repair” a reading. Preserve original script and raw digits; put safe digit canonicalization in a separate value. Avoid ambiguous-character substitutions in identifiers. Allow multiple candidates and abstention.

Official sources (checked 2026-11-29):
- PaddleOCR PP-OCRv5 language matrix: https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html
- PaddleOCR general OCR pipeline: https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html
- Tesseract traineddata guide: https://github.com/tesseract-ocr/tessdoc/blob/main/Data-Files.md
- Tesseract traineddata repository: https://github.com/tesseract-ocr/tessdata

## Vision and extraction pipeline

Recommended stages: bounded file validation/decode → orientation handling → per-image/per-region quality vector and recapture advice → independent card/side/orientation detection → card boundary and confidence → optional single rectification with transformation lineage → versioned template/region match with unknown/fallback state → least-destructive region preprocessing → OCR adapter → field parsing and provenance → separate normalization → field validation → conditional paired-side findings → review-ready versioned result.

Quality should cover blur, glare, exposure, shadows, effective text resolution, crop/boundary visibility, occlusion, compression, perspective, and orientation. A good background must not mask poor text-region quality. Return actionable recapture reasons. Thresholds and canonical dimensions require benchmark evidence. Preserve source-to-derived transforms and compare processed crops with originals; avoid aggressive operations likely to erase Persian dots or thin strokes. Templates should be immutable/versioned; low match must not force a nearest template. QR/barcode decoding remains an isolated optional adapter with separate status, provenance, payload limits, and no assumed trust.

## Architecture options and proposed baseline

| Option | Benefit | Cost/risk |
|---|---|---|
| Single service, inline processing | Simplest prototype/low volume | Inference ties up API capacity; fragile under variable latency |
| API/control plane plus durable queue/workers | Bounded resources, retries, burst handling, long jobs/review | More operational components, idempotency/state complexity |
| Managed OCR | Less model operations | Sensitive-data transfer, residency/retention/subprocessor/cost/provider coupling |
| Self-hosted OCR | Greater control of data and versions | Model operations, compute sizing, upgrades and support burden |

Recommendation is logical boundaries and a job-resource contract, not a technology or deployment selection. A low-volume implementation could run inline behind that contract; choose durable async only when measured latency/throughput/retry needs justify it. Separate private image objects from transactional job/results/review records. Use opaque IDs, bounded isolated decode/inference, idempotent stages, explicit authorization, versioned contracts and adapters. Select storage, database, queue, framework, provider, hosting and sync/async after requirements, privacy review and benchmark.

### Conceptual API/data contract

- `POST /v1/vehicle-cards`: submit at least one side, preferably creating a job; client reference/idempotency behavior and upload strategy remain TBD.
- `GET /v1/vehicle-cards/{id}`: authorized status/result.
- `POST /v1/vehicle-cards/{id}/review`: authorized correction/review event; preserve original OCR evidence.
- Optional signed callback and tightly authorized image access require product need and threat review.
- Return schema, pipeline, template, preprocessing, normalization and OCR model versions; job status; detected sides; image quality and warnings; per-field status, raw text, nullable normalized value, source side/region, candidates, engine score, separately calibrated confidence if available, validation findings and review state; cross-side findings.
- Model `not_submitted/unavailable`, `not_present`, `unreadable`, `occluded`, `uncertain`, `needs_review`, and `not_applicable` distinctly. A mismatch is a finding, not a replacement.

## Human review journey

Show relevant evidence crop and raw candidate, quality/assignment findings, and paired-side candidates. Reviewer confirms or enters a correction; authorization, actor, timestamp, reason and schema/version should be auditable. Keep corrected value separate from immutable OCR output. Reviewer UI, role model, escalation, correction retention and integrations remain open.

## Dataset and evaluation

Obtain approval for lawful/consented use and controlled access before collecting real samples. Record provenance/permission without unnecessary identifiers; originals stay outside Git in restricted storage; use synthetic/irreversibly redacted fixtures. Cover distinct physical cards, generations, sides/submission modes, scripts/digits, devices, conditions and difficult cases. Annotate side/boundaries/field boxes/exact visible text/safe canonical form/status and condition; independently double-annotate critical identifiers and adjudicate.

Freeze dataset, annotation guide, engine/model, preprocessing and evaluation versions. Split by physical card/vehicle before augmentation; keep near-duplicate captures/crops together; freeze final test. Report counts and confidence intervals, per field/side/quality bucket/generation; exact match for identifiers/categories; CER/WER for free text; side/card/field localization; full-document exact match; identifier false-accept among auto-accepted; coverage/abstention, calibration/error-coverage, review rate/time, latency and resources. Test realistic blur, glare, rotation, perspective, crop, resolution, compression, occlusion, exposure, shadows, mixed scripts/digits and layout drift. Do not tune thresholds on the final test set. No performance promise before measurement.

## Privacy, security and safety

Images and extracted personal/vehicle identifiers are sensitive project data. Minimize collection and retention; obtain explicit approval before any third-party processing and assess provider retention/training/residency/subprocessors. Define jurisdiction, purpose, controller/processor roles, notice/consent, access, retention, deletion (including backups/temp files), encryption, audit, incident handling and reviewer permissions with qualified counsel/security owners; this report makes no legal conclusion.

Treat uploads, decoders, OCR and decoded codes as untrusted. Bound bytes, dimensions/pixels, decompression, CPU/memory/time, concurrency and retries; verify signatures and decode in isolated workers; private object storage; authenticated object-level access and tenant isolation as applicable; rate limits; no remote URL fetching without approved SSRF-safe design; redact logs/traces/crash reports; never log images or raw identifiers by default. Preserve originals subject to approved lifecycle and audit correction events. QR/barcode payloads are untrusted, separate evidence.

Security primary source: OWASP File Upload Cheat Sheet, accessed 2026-11-29: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html

## Trade-offs, disagreements and unresolved matters

There is no evidence-based engine winner, performance estimate, cost estimate, quality threshold, card-generation coverage, or latency target. The OCR specialist cautions that the existing note’s stronger claim that PP-OCRv6’s matrix excludes Persian is not supported by the reviewed complete/version-specific evidence; this report therefore calls Persian support unverified rather than absent. The API/job-resource pattern is recommended as a contract, but sync versus durable async remains undecided. Sample field locations are hypotheses, not universal templates. User/domain confirmation and dataset evidence are prerequisites.

## Prioritized open questions

1. Which consumers/use cases and fields are required; who owns review?
2. Authorized domain source for field semantics, label variants, plate structure and VIN/chassis relation?
3. Jurisdiction, lawful use/notice, controller/processor, data residency, retention/deletion and provider permissions?
4. Expected volume, peak concurrency, latency/client timeout, availability and operational budget?
5. Dataset contributor permissions, representativeness, access controls, annotation ownership and withdrawal?
6. Required scripts/languages/card generations and field-specific normalization/validation?
7. Is QR/barcode decoding required, and what format/integrity evidence is authorized?
8. Which fields may be auto-accepted, with what risk thresholds and human fallback?

## Refined roadmap

See `APPROVED-BASELINE-CANDIDATE.md` for M1 Dataset and OCR Benchmark, M2 Image Processing, M3 OCR and Field Extraction, M4 API and Human Review, and M5 Evaluation and Production Hardening. These are proposals only; execution needs separate authorization.

## Approval checklist

- [ ] Confirm MVP actors, required fields, one-/two-side behavior and exclusions.
- [ ] Confirm domain semantics and whether VIN/chassis are comparable.
- [ ] Approve dataset authority, collection/annotation/access and third-party processing policy.
- [ ] Approve conceptual architecture/API direction while explicitly selecting or deferring stack, hosting, storage and sync/async.
- [ ] Approve field status/confidence/abstention and review ownership.
- [ ] Approve evaluation protocol and determine thresholds after baseline evidence.
- [ ] Approve separate image-quality, recognition, field-extraction and validation outputs; keep raw OCR scores distinct from calibrated confidence.
- [ ] Approve immutable machine snapshots and append-only human review events/effective view.
- [ ] Approve M1–M5 roadmap and milestone gates.
- [ ] Approve privacy/security owners and resolve jurisdiction/lifecycle questions.
- [ ] Explicitly authorize a subsequent implementation task; this report itself does not authorize implementation.
