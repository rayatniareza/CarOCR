# Proposed OCR Pipeline

## Logical flow

`Upload → File Safety → Image Quality → Card/Side Detection → Rectification → Region Localization → OCR → Field Parsing → Normalization → Validation → Cross-Side Reconciliation → Human Review → Result API`

## Component boundaries

1. **Intake** — accepts image bytes, enforces size/type limits, assigns request/correlation IDs.
2. **Image safety** — validates actual file signature, decodes in resource-limited worker, rejects malformed/oversized images.
3. **Quality assessment** — estimates blur, glare, exposure, crop, resolution and perspective; can request recapture.
4. **Card detector** — finds card quadrilateral and side/orientation.
5. **Rectifier** — perspective transform to canonical plane; retains original image and transformation metadata.
6. **Template/region locator** — maps known layout regions to field keys; template is versioned.
7. **OCR adapter** — interchangeable engine interface; supports language/script-aware routing.
8. **Field parser** — converts OCR spans into field candidates using layout, label anchors and field-specific rules.
9. **Normalizer** — produces canonical forms without discarding raw recognition.
10. **Validator** — applies syntax/length/checksum/controlled-vocabulary checks where justified.
11. **Reconciler** — compares duplicated values across sides; emits mismatch findings, never silent overwrites.
12. **Review service** — allows human confirmation/correction and records audit trail.
13. **Result service** — returns versioned structured output.

## Architectural principles
- Keep OCR engines behind adapters.
- Separate text detection, text recognition, layout localization, parsing and validation.
- Preserve original image and all transformation lineage subject to retention policy.
- Run CPU/GPU-heavy inference in bounded workers; do not block API threads for long jobs.
- Use asynchronous jobs if measured processing time, throughput or retry needs justify them; synchronous processing may be simpler for a low-volume MVP.
- Make operations idempotent and safe to retry.
- Keep template version, OCR model version, normalization version and schema version in every result.

## Open design decisions
- Single service vs API + worker
- Synchronous vs asynchronous job contract
- Local/self-hosted inference vs approved external provider
- OCR engine and model versions
- Template-based extraction vs learned layout model
- Storage provider and retention period
- Whether a correction UI is part of this product or provided by an integrating system
