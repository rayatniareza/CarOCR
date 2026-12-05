# Document geometry and field localization audit

Follow-up tool verification and owner checkpoint:
[`REAL-TEMPLATE-ANNOTATION-REVIEW.md`](REAL-TEMPLATE-ANNOTATION-REVIEW.md).
The interactive-testing limitation below describes this earlier milestone.

## Outcome

The opt-in synthetic geometry audit is executable and tested. **Real-card
localization remains unverified.** Both approved private references abstained with
`background_or_tight_crop_ambiguous`, zero localized fields and zero accepted
values. This does not prove that the actual cards are incomplete. No synthetic
coordinates were applied to them.

The existing V1/V2 business extractor, recognition and acceptance policies remain
unchanged. No dependency was installed and no image was sent externally.

## Capability / implementation / evidence

| Capability | Functions | Evidence and limitations |
|---|---|---|
| Decode and EXIF | Existing `imaging.preprocess`; `document_geometry.exif_transform` | All eight EXIF transforms tested against Pillow pixel locations. Existing quality placeholders are not claimed as detectors. |
| Placement and margins | `document_geometry.detect_boundary` | Uniform-border contrast/components/convex quadrilateral prototype; margins and off-center cases tested. Not a general cluttered-background detector. |
| Safe rejection | `detect_boundary`, `validate_corners` | Clipping, multiple cards, featureless images and degenerate corners tested. Limited controlled coverage, not comprehensive rejection proof. |
| Perspective and skew | `rectify`, `compose`, `inverse` | Homographies, continuous pixel-edge coordinates and inverse original mapping; round trips tested. |
| Cardinal orientation | `localization_audit.orientation` | Synthetic color-landmark direction; label fallback is provisional, not template identity. Portrait/upside-down/EXIF captures exercised. No learned real-card pose model. |
| Registration and identity | `registered_frame` | Clustered synthetic fiducials plus exact template-anchor verification. Existing text-anchor extension has no verified real-card registry. |
| Value/label separation | `localize_fields` | Explicit regions, not equal row slicing. Registered geometry does not require readable label OCR; contradictory known labels withhold assignment. Both policies tested. |
| Provenance | `audit` transformations and field `originalPolygon` | Original → EXIF → plane → orientation → template, plus inverse. |
| Visual debugging | `save_debug` | Six numbered images, exact pixel boxes, label overlays and individual value crops. Missing stages explicitly marked; no fabricated crops. Derived EXIF stripped. |
| Manual reference | `docs/tools/annotate-card.html`, `audit(..., manual=...)` | Offline page, source SHA-256 binding and explicit verification. Source binding/metadata tested; interactive browser workflow not end-to-end tested. |
| Business extraction | Existing `extraction.extract_side`, `extract_field` | Unchanged. Audit accepts no business values and does not evaluate validators. |

Core tests: `tests/test_document_geometry.py`. Existing text-anchor, homography,
capture and provenance checks remain in `tests/test_extraction.py`.

## Controlled A/B/C/D results

Additional fixtures in `tests/fixtures/geometry_audit/` leave V1/V2 fixtures
untouched. Sixteen captures include thirteen valid and three clipped/multiple/
unsupported cases, plus nonuniform synthetic back rows. Ground truth comes from
renderer transforms, not OCR. These repeat a small number of synthetic contents:
they are not independent vehicles, a held-out recognition dataset or real accuracy.

All arms use local Tesseract, `fas+eng`, PSM 6:

| Arm | Input | Exact match | CER |
|---|---|---:|---:|
| A | Whole corrected capture, oracle spatial token association for scoring | 66/115 (57.4%) | 45.93% |
| B | Automatically registered value ROIs | 111/115 (96.5%) | 1.98% |
| C | Renderer ground-truth ROIs | 111/115 (96.5%) | 3.09% |
| D | Same C regions plus existing field preprocessing | 111/115 (96.5%) | 1.23% |

A is not an automatic semantic business parser. C/D rectify via known renderer
geometry before cropping. B/C have different resampling paths; C is a geometry
oracle, not a guaranteed recognition upper bound.

- Corners detected: **13/13** valid cases; mean error **5.40 source pixels**,
  minimized across cyclic/reversed corner ordering.
- Orientation and template identity: **13/13** each.
- Invalid/unsupported rejection: **3/3**.
- Mean field ROI IoU **.9751**, value containment **1.0**, adjacent-value
  contamination **0**.
- Assignment: **115/115**, requiring correct template, registered assignment,
  IoU ≥ .90, containment ≥ .99 and foreign-ink fraction < 1e-6.
- Mean seconds/capture: geometry **1.498**, A **.359**, B crop OCR **.798**,
  C **.802**, D **.812**. B end-to-end additionally includes geometry.

Containment uses dark-pixel bounding polygons, not manually traced glyph masks.
Contamination measures other value ink, not all labels/background. Small correlated
sample confidence intervals must not be interpreted as population guarantees.

Preserved artifacts:

- Initial `geometry-audit-controlled-results.json` and
  `geometry-audit-synthetic-debug/`.
- Corrected `geometry-audit-controlled-results-v2.json` and
  `geometry-audit-synthetic-debug-v2/`.

JSON includes per-field observations, metrics, timing, transforms, engine/model
hashes and settings. Public images and OCR artifacts are synthetic only.

## Root causes

1. **Geometry/registration:** Initial skew/perspective cases had boundaries but
   failed landmark registration. Interpolated color fragments inflated global
   color-mask bounding boxes. The opt-in fix groups connected landmark components,
   ignores isolated fragments and rejects competing sizable clusters. Exact anchor
   verification remains required. Regression tests cover halos and ambiguity.
   The unchanged legacy extractor does not receive this opt-in fix.
2. **Localization/assignment:** Final controlled ROIs satisfy all recorded
   criteria. This provides no justification for guessed real row coordinates.
3. **Recognition/normalization:** All four remaining B/C/D misses are plates
   (0/4 in every arm). Ground-truth crops still fail: placement alone does not
   explain residual errors. Mixed-script recognition, missing digits and ordering
   remain unresolved. D reduces edits, not exact-match failures. Recognition
   versus normalization is not further causally isolated here.
4. **Validation:** No validator or business acceptance is exercised; validation
   failure rates, acceptance precision and calibration are unavailable.
5. **Real evidence:** Preliminary PSM 11 label clues are not PSM 6 benchmark
   results, verified corners, field-value truth or official layout evidence.

Back annotation order: usage, system, type, model_year, capacity, fuel_type,
color, engine_number, chassis_number. Real body/serial regions remain unresolved
and must be verified from actual visible content, not extrapolated equal rows.

## Private diagnostics and annotation

Approved private root:
`C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202`.
`front-audit/` and `rear-audit/` contain six files and debug metadata. Only the
original stage is established; later stages are explicitly marked unavailable
and field directories are empty. These historical outputs predate the latest
metadata-stripping change and remain private. Other sample files were not opened.

Open `docs/tools/annotate-card.html` directly in a local browser. Select only an
approved file, click actual visible corners, rectify, and draw separate visible
value/label boxes. Do not mark missing corners as visible. Save verified JSON
under the private root, never in Git. Optional truth must be independently
transcribed. The page records displayed EXIF-corrected coordinates and source
SHA-256. A per-image manual reference is not an official reusable template.

```powershell
$env:TESSERACT_CMD = 'C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.localization_audit `
  --image '<approved image>' --manual '<private annotation JSON>' `
  --output '<new private directory>'
```

Real C/D scoring still requires private evaluation and verified values. The public
synthetic runner intentionally refuses real data. Do not copy sensitive OCR,
geometry or identifiers into public reports.

## Verification and reproduction

Executed successfully with process-local `TESSERACT_CMD`, `SYNTHETIC_FONT` and
`RUN_REAL_OCR=1`:

```powershell
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -q
```

**78 tests run, 77 passed, 1 POSIX-only skip**, 80.838 seconds; actual Tesseract
integration enabled. Also executed fixture generation, both controlled benchmark
runs, focused tests, three corrected skew/perspective probes and two private
reference audits. SHA-256 checks: **zero mismatches across 23 frozen V2
implementation files and 18 geometry fixture files**. Reliability tests passed.

```powershell
.\.venv312\Scripts\python.exe -B -m tests.geometry_benchmark `
  --output '<new synthetic JSON>' --debug-root '<new synthetic debug directory>'
```

Next gate: verified private corners, separate ROIs and independently transcribed
truth. General boundary detection, real registration/accuracy, calibration and
production readiness remain unverified. No approval to deploy, install dependencies
or resume alternative-engine benchmarking is inferred.
