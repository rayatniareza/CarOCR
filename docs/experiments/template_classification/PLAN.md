# Isolated multi-template classification experiment

## Pre-execution acceptance criteria

- Read only the 15 authorized sources and existing candidate manifests; do not
  run normalization or OCR. Preserve annotation/reference/source fingerprints.
- A uses QR geometry detection only (`detect`/`detectMulti`, never decode).
- B evaluates three-finder geometry independently, plus positive observed
  wire/security-panel and fixed-print layout evidence; QR absence is never wire.
- C matches only explicitly inspected static classification-feature regions;
  no whole-image or value-region similarity. Such regions are classification
  landmarks, **not new field ROIs**. QR interiors/barcode payloads are excluded.
- D combines positive evidence, records contradictions and can abstain.
  Family, side and specific printed-layout identity remain separate.
- All numerical scores are uncalibrated measurements, never probabilities.
- Evaluate all normalized candidates; aggregate at unique source level without
  counting candidates as independent cards. Original-image QR diagnostics remain
  separate from normalized-candidate classification.
- Use a draft registry companion rather than weaken `TemplateRegistry`'s existing
  approved-reference/alignment/anchor requirements. No operational integration.
- Preserve the seven owner rectangles, four absent fields, reading angles,
  pending reference approval, source identity and four-pixel overlap exactly.
- Test positives, absent/unreadable QR, barcode/square distractors, conflicting
  evidence, unknown/unsupported/failed inputs, candidate disagreement, registry
  lookup and refusal to activate drafts, annotation hash parity and browser export.
- Evaluate lighting, blur, minor shift and downsampling using the same references;
  these are sensitivity checks, not independent validation or accuracy.
- All real crops, references and source-bound records remain private. Owner
  confirmations export JSON without changing proposed results or activating ROIs.

No dependencies, models, OCR, normalization changes, field rectangles, deployment,
commits or pushes. Stop after owner visual review.
