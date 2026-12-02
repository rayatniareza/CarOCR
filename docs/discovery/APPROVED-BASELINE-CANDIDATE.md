# Discovery refinement — approved-baseline candidate

**Status: Candidate for explicit final user approval.** “Conditionally approved” discovery is not implementation authorization. No application code, dependencies, migrations, deployment artifacts, or runtime configuration are part of this refinement. It remains permissible to revise this documentation after approval.

**Evidence boundary:** Project notes describe two images of one sample card (front/back); those images and identifiers are not in this repository. Catalog labels and placement notes are sample-derived, not an official or exhaustive schema. Public OCR model language listings establish candidate availability only, not accuracy on this document type. No accuracy/latency/cost targets are claimed.

## 1. Proposed MVP baseline

### Required MVP functionality

“Required” here means required capability in the proposed MVP, not that every field must appear on every card.

1. Accept front-only, back-only, and paired submissions; represent missing-side data explicitly and never infer it.
2. Validate supported image content and resource limits; process untrusted input in bounded/isolated stages.
3. Report side/orientation/card-detection outcomes independently of OCR; allow unknown.
4. Assess image quality by relevant dimensions/regions and provide actionable recapture guidance. Thresholds remain unselected pending dataset evidence.
5. Use versioned layout hypotheses and preserve location/transform provenance; do not force unknown layouts into a template.
6. Extract the provisional catalog fields in `docs/product/FIELD-CATALOG.md` only when visibly supported, with raw OCR text, source side/location, status, engine/model provenance, and safely separate normalized candidates.
7. Keep image quality, recognition, field assignment, and validation as distinct dimensions; keep raw engine scores separate from calibrated confidence.
8. Report field-level validation results and paired-side findings without overwriting candidates. Front `vin` and back `chassis_number` remain independent unless domain evidence approves a comparison.
9. Provide an API contract and append-only human review data model. Preserve each machine output snapshot; corrections are separate events/effective views.
10. Define a consented dataset, annotation guide, leakage-safe benchmark, and evidence-based release gates. No invented accuracy targets.
11. Keep original samples restricted outside Git; use synthetic or irreversibly redacted repository fixtures. No external OCR processing without explicit approval.

### Deferred functionality

- Select OCR engine/model only after M1 benchmark. Candidate comparison is PP-OCRv5 Persian/Latin routes and Tesseract `fas`/`eng`; version compatibility and runtime need verification at that time.
- Numeric thresholds for confidence, image quality, auto-accept, review, recapture, latency, throughput and availability.
- Confirmed dictionaries, semantics, identifier rules, plate decomposition and requiredness.
- Production review UI (may be supplied by downstream integrator), signed webhooks, bulk upload, remote-URL ingestion, storage/provider/hosting, database/queue/framework, sync-versus-async execution, and tenant model.
- QR/barcode decoding, custom-model training, historical result migration, and any automatic learning from reviewer corrections.

### Out of scope

- Legal authenticity, ownership, registry, or person/vehicle verification.
- Automatic high-impact decisions based solely on OCR.
- Treating QR/barcode payload as authoritative or silently merging it with OCR.
- Inferring absent or unreadable personal/vehicle identifiers.
- Sending original samples to a third party without explicit user authorization.
- Production deployment or implementation under this discovery task.

## 2. Field schema

See the structured `docs/product/FIELD-CATALOG.md` for stable keys, documented Persian labels, side, type, optional status, normalization, candidate validation, criticality and impact.

### Requiredness policy

No candidate field is declared universally required. All cataloged OCR fields are **optional in each response** and **candidate extraction scope**, conditional on side, visibility, applicable layout and confirmed semantics. Business-required fields must be decided by consuming workflow before implementation. The `required/optional` designation does not claim a field is mandatory on the card.

### Identifier and label safeguards

- The catalog documents `شماره ملی / شماره شناسه ملی` as label alternatives but does not establish they are semantically equivalent.
- Front `vin` and back `chassis_number` are separate stable keys. No equivalence, equality check, or reconciliation is assumed absent domain evidence.
- No unlisted Persian label variants, allowed values, check digits, character sets, or legal semantics are asserted.
- Retain raw string and original script; only separately store safe, approved normalization. Never guess, coerce identifiers to numbers, drop leading zeroes, or auto-correct ambiguous glyphs.

## 3. Confidence and validation architecture

Do not expose a single blended confidence score by default.

| Dimension | Level / contents | Semantics |
|---|---|---|
| Image quality | Per image and, where feasible, field region: blur, glare, exposure/contrast, shadows, effective text resolution, crop/boundary visibility, occlusion, compression, perspective; method/version, measurement or unavailable, status, reason/recapture advice | Describes input suitability, not text correctness. A composite disposition is only a summary; thresholds await benchmark. |
| Text recognition | Immutable raw OCR output, geometry, engine/model/version, exact raw engine score and its documented scale; optional calibrated recognition confidence plus calibration version/scope | Raw engine score is not a probability. Calibrated score only after held-out calibration evidence; retain null if unsupported. |
| Field extraction | Candidate-to-field assignment status/evidence, region/template/label provenance, alternatives, optional separately calibrated assignment confidence | Estimates whether the recognized span belongs to the field. A legible string may be assigned to the wrong field. |
| Validation | Rule ID/version, outcome (`pass`, `fail`, `not_run`, `indeterminate`), severity and evidence; cross-side consistency separate | Categorical result, not confidence or proof. Failed checks flag/review; they never rewrite the original. |

Image quality measurement confidence (when an algorithm supplies it) must not be confused with the image-quality value or OCR confidence. Do not automatically combine the four dimensions into a product probability. Any future composite score requires explicit definition, held-out calibration, documented intended interpretation, and approval.

## 4. Human review model and API

Each processing run creates an immutable extraction snapshot. Review action appends a separate, attributed event; the current effective answer is a derived view, never the source of truth for OCR history.

### Conceptual records

- **Submission:** opaque ID, owner/tenant scope, submitted sides, lifecycle status and timestamps.
- **Image asset:** side, private object reference/checksum, limited media metadata, quality findings, transforms and lifecycle state.
- **Processing run:** immutable run/configuration versions and outcome.
- **Extraction snapshot:** immutable raw OCR, machine candidates, validation findings, model/engine provenance and schema/template versions.
- **Field observation:** stable key, side/region, raw string, normalized candidate, confidence dimensions, validation results and field state.
- **Review event:** append-only event with authenticated actor, target snapshot/field, action, server timestamp, reason code/comment policy, optional separate corrected value/status, and expected field version.
- **Effective field view:** current selected value and review status with origin link (machine observation or event), field version; derived and rebuildable.
- **Audit event:** access/export/deletion/admin actions, logged without duplicating sensitive values.

### Proposed review actions

Accept/confirm a machine candidate, replace the effective value with a separately stored correction, mark unreadable/not applicable, or request follow-up. “Accept” means transcription review only; it does not assert legal validity, ownership, or authenticity. Whether corrections may target raw versus normalized representation, required reason codes, reviewer separation-of-duties, and status transitions remain approval questions. Recommendation: never permit editing raw OCR output.

### Candidate API resources

- Create a submission and obtain upload instructions (idempotency required).
- Retrieve submission status and summary.
- Retrieve immutable run/snapshot.
- Retrieve effective field view and field-level version.
- Append a review event with expected version; stale edits return conflict/current version instead of silently overwriting.
- Retrieve authorized, paginated review history.
- Optional reprocessing creates a new run and preserves previous snapshots.

Candidate paths and full response semantics are in `docs/architecture/API-CONTRACT.md`. Every object/action needs authorization; audit image/crop access. Define retention/deletion of images, derivatives, snapshots and review history before production. Idempotency scope/expiry, concurrent edits, UI ownership, review roles and audit-retention exceptions remain unresolved.

## 5. Dataset specification and benchmark protocol

### Dataset governance and coverage

- Use only samples with documented permission for intended OCR development/evaluation and annotation; explicitly approve vendor/cloud use if applicable. Resolve jurisdiction, notice/consent, withdrawal, retention, deletion and training reuse with qualified privacy/legal reviewers.
- Keep originals and annotations in approved restricted storage outside Git. Keep operational metadata to the minimum; avoid GPS and unnecessary device identifiers. Repository fixtures are synthetic or irreversibly redacted.
- Sample distinct physical cards/vehicles across supported generations, both sides, front-only/back-only/paired workflows, capture devices/conditions, scripts/digit forms, and legibility states. Include difficult real captures (blur, glare, exposure, shadows, tilt, crop, occlusion, compression, low resolution and layout drift).
- Record a pseudonymous dataset card/group ID and permission scope without placing identifiers in names or ordinary logs. The grouping key itself is sensitive and access restricted.
- Determine the number of distinct cards and images from anticipated strata, desired confidence-interval precision and annotation capacity; do not invent a sample count here.

### Annotation format (conceptual, versioned JSONL or equivalent)

One record per image/submission side, with restricted references rather than embedded images:

- `datasetVersion`, `annotationGuideVersion`, pseudonymous `groupId`, `submissionId`, `imageId`, side label (`front|back|unknown`), source-image reference, card boundary/polygon and coordinate-frame metadata.
- Capture/quality labels: approved device class (optional), resolution/format, EXIF-orientation handling, capture condition tags, defect regions (polygon + type/severity), crop/occlusion visibility, layout/template ID or `unmatched`.
- `fields[]`: stable `fieldKey`, side, region polygon/box, verbatim visible transcription in original script (sensitive; restricted), optional safe normalized candidate with rule version, status (`legible|partially_legible|ambiguous|unreadable|absent|occluded|not_applicable|not_scored`), annotator uncertainty, and field/rule evidence.
- Separate `qualityAnnotations[]` from text transcriptions. Optional text-line/word boxes support localization evaluation.
- Annotation provenance: annotator pseudonymous ID, independent/adjudication status, adjudicator decision and rationale (restricted).
- QR/barcode labels, if later authorized, use a separate modality and payload provenance; not merged into OCR ground truth.

Never fill illegible text by contextual inference. Keep verbatim transcription and canonical values distinct. Double-annotate critical identifiers independently and adjudicate disagreements; mark unresolved cases unscorable and report their frequency. Annotation itself contains sensitive values and receives access controls/audit.

### Splits, systems and protocol

1. Deduplicate by card/document identity using controlled metadata, perceptual similarity and manual review of borderline pairs. Group all sides, repeated captures, burst shots, derived crops, re-encodes and perturbations of one physical card in a single partition.
2. Create train, validation/calibration, and frozen test partitions with group-stratification across generation/side/condition where cohort size permits. Choose proportions and sample counts before model comparison based on cohort sizes and precision needs; document limitations if strata cannot be represented. Do not let partition ratios split a card group.
3. Maintain a separately tracked robustness set or controlled perturbation set; do not leak perturbations of frozen test cards into development. A future temporal/external holdout is desirable if data permits.
4. Freeze and record dataset manifest, annotation guide, exclusions, split manifest, engine/package/model versions, preprocessing/configuration, template/schema, normalization rules and evaluation code.
5. Compare candidate OCR configurations on equivalent inputs/preprocessing where possible. Report per-field/side and front-only/back-only/paired results. Calibrate confidence and choose review policies on validation data only; never tune on final test.
6. Report sample denominators and confidence intervals; report unscorable/absent/not-present cases and abstention rather than silently removing them.

### Metrics (no preset targets)

- Exact match per field after approved field-specific normalization; verbatim exact match where useful.
- CER/WER for text with explicit Unicode/script normalization and empty-reference handling. Does not replace exact-match identifier metrics.
- Critical identifier false-accept/harmful confident error rate among auto-accepted outputs.
- Front/back/unknown classification counts, per-class measures; card detection/localization under a predeclared geometric criterion; field localization precision/recall.
- Full-document exact match with explicit required/available-field and abstention semantics; separate single-side and paired submissions.
- Coverage and abstention/review rate alongside quality; confidence calibration/error-coverage, human correction rate and review time.
- Latency and resource use when deployment conditions are specified.
- Breakdown by field, side, script/digit type, layout/generation, quality condition and availability status.

No accuracy, calibration, false-accept, latency, or coverage targets are selected until baseline and risk/capacity review. Two sample images cannot substantiate such claims.

## 6. M1–M5 roadmap

Milestones are proposed sequencing, not implementation authorization. Each requires an explicit scope/budget/data approval before execution.

### M1 — Dataset and OCR Benchmark

Approve dataset permissions, storage/access/retention, annotation guide, sample strata and split method; collect/annotate authorized data; freeze benchmark; compare candidate OCR configurations with versioned reproducible protocol. Output: baseline error/coverage/calibration report and field-specific error analysis, without target claims unsupported by evidence.

**Gate:** permission, annotation/adjudication and leakage controls verified; final test frozen; no third-party processing without explicit authorization.

### M2 — Image Processing

Specify and evaluate safe decode/orientation, quality dimensions, actionable recapture, card/side/orientation detection, boundary localization/rectification, template match/fallback and conservative region preprocessing. Preserve originals and transform lineage. Keep image-quality signals separate from recognition.

**Gate:** deterministic versioned transforms; unknown side/layout and unsafe geometry can abstain; subgroup results across quality and generation; thresholds established from representative data, not guessed.

### M3 — OCR and Field Extraction

Integrate the selected (benchmark-supported) adapter; implement field mapping, candidate/status handling, safe versioned normalization, validation findings, and independent confidence dimensions. Keep QR/barcode out unless separately approved.

**Gate:** raw OCR immutable; field assignment distinct from recognition; validation never silently corrects; per-field exact-match/false-accept and calibration evidence reviewed.

### M4 — API and Human Review

Specify/implement only after separate authorization: submission/job resources, versioned result contract, authorization, review-event append model, effective view, optimistic concurrency, idempotency, audit and retention. UI may be integrating-system responsibility.

**Gate:** authenticated review/correction events preserve original snapshots; conflicts and concurrent edits tested; object-level access, deletion and redaction requirements approved.

### M5 — Evaluation and Production Hardening

Run frozen end-to-end evaluation, robustness/adversarial upload tests, privacy/security review, access/log redaction, retention/deletion verification, operational monitoring, rollback and limited-pilot readiness.

**Gate:** owners approve numerical thresholds based on baseline and risk review; no unresolved critical/high security findings; legal/privacy and provider reviews complete; rollback and human fallback exercised. No deployment is authorized by this candidate.

## 7. Unresolved decisions and conflict handling

1. Required fields by consumer; whether all candidate catalog fields belong in first extraction scope.
2. Domain meanings/authoritative rules for national-ID label variants, system/type/model/capacity, plate components, body/serial numbers, and supported card generations.
3. Whether VIN and chassis number are equivalent for any specific card version. Current decision: **independent; no comparison** absent domain evidence.
4. Human-review roles, UI owner, acceptance meaning, reason policy, raw/normalized correction behavior, concurrency, audit retention and deletion exceptions.
5. Dataset permissions, jurisdiction, sample availability/strata, annotation resourcing and permitted vendor/training use.
6. Confidence calibration method, validation rules, image quality gates and thresholds; all require benchmark evidence.
7. Engine/model, hosting/provider, upload/storage, stack, sync/async, workload/cost targets.
8. Whether barcode/QR belongs in any later milestone.

**Specialist alignment:** Specialists converge on immutable OCR evidence, field-level provenance, four separated confidence/validation dimensions, group-based splits, abstention, and no invented thresholds. Their independent emphasis differs on endpoint shapes and which statuses to expose; those are preserved as candidate design alternatives, not silently decided. No factual disagreement changes the core safety decisions. Existing OCR source uncertainty about PP-OCRv6 Persian support remains as recorded in the original discovery report.

## Final approval items

- [ ] Approve the candidate MVP required/deferred/out-of-scope boundary.
- [ ] Approve `FIELD-CATALOG.md` as a provisional schema, including all fields optional at response level and pending domain confirmation.
- [ ] Confirm no VIN/chassis equivalence check until evidence is supplied.
- [ ] Approve confidence dimensions and validation statuses as separate outputs.
- [ ] Approve immutable extraction snapshots, append-only review events, and effective-view model; resolve outstanding review-policy choices.
- [ ] Approve dataset governance, annotation schema, grouped split and benchmark protocol; authorize sample collection separately.
- [ ] Approve M1–M5 sequencing and gates.
- [ ] Resolve prioritized product/domain/privacy/operational questions or explicitly defer each.
- [ ] State whether this documentation baseline is approved. **Approval here is not authorization to implement, deploy, collect/transfer real samples, or use third-party processing. Those require separate explicit authorization.**
