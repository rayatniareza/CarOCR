# Product Brief

## Problem
Manual transcription of Iranian vehicle-card information is slow and error-prone. The product should accept photographs of the front and/or back of a vehicle registration/identification card and return structured candidate values with traceable confidence and review status.

## Intended outcome
A reusable OCR capability/API that downstream applications can integrate. A standalone end-user application is not assumed yet.

## Primary users (hypotheses)
- Operators who capture or upload vehicle-card images
- Reviewers who correct uncertain extracted fields
- Integrating applications/services that consume normalized card data
- Administrators who manage templates, users, retention and audit

## Core workflow
1. Upload front and/or back image.
2. Validate file and image quality.
3. Detect side and card region; rectify perspective if needed.
4. Locate field regions and run OCR.
5. Parse candidate fields and normalize safely.
6. Apply field-specific validation and cross-side consistency checks.
7. Return structured result with confidence and provenance.
8. Route low-confidence/conflicting fields to human review.
9. Persist only according to configured retention policy.

## MVP candidate scope
- Front/back image intake
- Side classification and basic quality checks
- Field extraction for visible fields listed in `FIELD-CATALOG.md`
- Persian/Latin mixed text and digit normalization
- VIN, plate, engine/chassis/serial identifier validation checks
- Field-level confidence/provenance
- Human correction-ready response model
- Evaluation harness and redacted test fixtures

## Explicitly out of scope until approved
- Official vehicle registry integration
- Ownership verification or legal authenticity determination
- Automated decision-making based solely on OCR
- Production mobile apps or full case-management UI
- Automatic decoding/trusting of QR payloads without a defined format
- Training a custom model before baseline evaluation proves it necessary

## Product success
Success thresholds must be agreed after dataset collection. Do not set arbitrary accuracy promises from the two supplied images.
