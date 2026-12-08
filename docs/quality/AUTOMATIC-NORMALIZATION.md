# Automatic card normalization

Follow-up: [`TIGHT-CROP-INVESTIGATION.md`](TIGHT-CROP-INVESTIGATION.md) adds an
observed tight rounded-outline path (`card-normalization/2`). Surrounding side
margins are no longer universally required. Real-reference completeness remains
unverified; the earlier version-1 protocol/results below are retained.

## Acceptance protocol (defined before implementation)

The reusable stage must not accept field ROIs, field values, manual corners or
per-image orientation overrides. Reuse bounded decode, homography and coordinate
utilities. Use unchanged local Tesseract only for printed-label orientation
evidence; do not extract values or optimize recognition. Reject uncertain
boundaries, orientation and unsupported aspect geometry.

Planned tests:

- Cardinal and EXIF transforms, skew/perspective, margins/placement, source
  resolution changes and tight complete captures with visible external edges.
- Reject clipped, edge-indeterminate, featureless, multi-card and unsupported
  geometry. Never substitute image bounds for unobserved physical corners.
- Forward/inverse corner and independent printed-feature displacement metrics;
  fixed dimensions without anisotropically stretching an unknown card shape.
- Preserve original bytes/hash and geometric provenance; failures produce no
  successful normalized image. Real outputs remain in approved private storage.
- The existing annotation tool must accept a normalized PNG in ROI-only mode,
  without corner selection or any second resampling/geometric correction.
- Frozen V1/V2 implementation/fixture hashes and full actual-Tesseract tests.

Canonical settings are provisional implementation settings unless backed by
verified physical/layout evidence. A planar quadrilateral alone cannot determine
its true physical aspect ratio under arbitrary perspective. Do not equate stable
fixed output size with verified undistorted physical dimensions.

Results and reproducible commands will be appended after execution.

## Result — supported prototype, real-reference acceptance blocked

Implemented `vehicle_ocr/image_normalization.py`. **The two approved real files
are rejected, so this task's real-reference delivery/acceptance is not complete.**
Do not open or annotate a purported normalized rear image: none was generated.
No manual corners, pose override, perspective adjustment or crop is requested as
a workaround.

Both `rear.jpg` and `front.jpg` return:

```json
{"status":"rejected","reason":"background_or_tight_crop_ambiguous","normalizedPath":null}
```

This means the implemented detector cannot establish their physical external
edges; it does not prove that the underlying cards are incomplete. Treating the
1031×629 file bounds as card corners would manufacture evidence. No such fallback
is present.

### Executable stage and boundaries

`image_normalization.normalize(raw_bytes, recognizer, config)` returns normalized
PNG bytes (or `None`), versioned metadata and diagnostic stage images. The CLI
calls this same function. The callable is also the required entry point for
subsequent operational normalization: there is no separate annotation geometry
algorithm in the normal workflow.

It reuses the bounded `imaging.preprocess` decoder, `document_geometry` boundary/
homography/composition/inverse functions and `label_evidence.observe`.

1. Decode with existing size/resource limits and apply EXIF.
2. Detect a contrast-separated connected quadrilateral against a sufficiently
   uniform external background. The higher-resolution call requires visible
   background at the image edge, not artificial padding. Reject clipping and
   multiple card-sized components.
3. Reject sparse internal printed frames; refine four external edges with
   observed contrast transitions, robust straight-line fits and intersections.
   At least 48/60 samples on each side must support an edge.
4. Build a perspective probe and determine reading orientation from global
   static printed labels at all four cardinal rotations. Existing local
   Tesseract `fas+eng`, PSM 11 is used only for orientation evidence. At least
   three distinct labels and a two-label lead are required. No field ROIs,
   expected values or fiducial/template registration are consulted.
5. Apply the aspect policy below and compose boundary/pose/fitting transforms.
   Generate the final output with one resampling from the decoded source,
   not successively resampled probes.
6. Preserve exact original bytes, source/output SHA-256, EXIF mapping, physical
   boundary evidence, forward/inverse transforms, output dimensions and card box.
   No raw OCR/values are returned or saved by this stage.

Metadata version: `card-normalization/1`. This is geometry, not template identity,
business acceptance, document authenticity or completeness-of-visible-fields
verification. The frozen V2 API pipeline is deliberately not rewritten or
activated with unapproved real layouts. Once reference/coordinates are approved,
new localization must consume this callable's output frame and inverse mapping.

### Aspect ratio and dimensions

| Configuration | Output | Card aspect policy |
|---|---|---|
| `normalization-synthetic-config.json` | 1600×1200 (4:3) | Known synthetic renderer plane, not Iranian dimensions; explicit metric perspective rectification |
| `normalization-provisional-config.json` / default | 1600×1000 (8:5 canvas) | Physical card ratio **unknown**; preserve observed near-rectangular shape and fit isotropically, or reject |

8:5 is a provisional implementation canvas choice, not a measured physical card
size, official specification or ratio inferred from the real file dimensions.
For unknown physical aspect, projective severity above .025 is rejected rather
than forced to a guessed rectangle. Up to 4% intentional canvas area may be white
fit padding, recorded in `cardBox`; source margins are not retained.
The intermediate rounded raster can introduce subpixel scale quantization;
this is not an intentional anisotropic fit to arbitrary output dimensions.

A quadrilateral alone does not determine the true metric aspect ratio under
arbitrary perspective with an uncalibrated camera. A known-layout aspect profile
is an explicit caller trust assertion, not automatically verified layout identity.
Do not apply the synthetic ratio to real cards. Real arbitrary-perspective
acceptance remains blocked without independently established aspect evidence.

### Measured geometry robustness — synthetic only

Dataset: `tests/fixtures/normalization_v1/`, 20 cases, separate from frozen V1/V2.
Includes back/front, cardinal rotations, EXIF, 7-degree angular skew, perspective,
different margins/placement, half/double resolution, tight complete external
margins, partial captures, multiple cards and incompatible frontal aspect.

Final results: `normalization-synthetic-v2/results.json`.

| Metric | Measured result |
|---|---:|
| Valid captures normalized | 16/16 |
| Invalid/incompatible captures rejected | 4/4 |
| Correct reading orientation / fixed 1600×1200 size | 16/16 each |
| Minimum source boundary IoU against renderer truth | .999690 |
| Renderer printed-row center displacement | .029 px mean; .312 px maximum |
| Actual dark-ink printed-label centroid displacement | .075 px mean; .846 px maximum |
| Mean normalization seconds/case | 1.736 |

Independent renderer label positions are used **only by evaluation**, never
passed into normalization. Dark-ink centroids compare real output pixels within
known synthetic label regions to the clean renderer reference; no text-value
accuracy is scored. This does not validate Persian real-card row consistency.
Results are transformed versions of few synthetic contents, not independent
real cards or population confidence estimates.

An old fixture named `back-unsupported` is geometrically normalized while its
unsupported identity marker remains unchanged. This is intentional: the new stage
does not identify supported templates or relax their rejection in the unchanged
downstream extractor.

Initial `normalization-synthetic-v1/` results are retained. The final rerun adds a
sparse-internal-frame safety check without changing the reported 20-case results.
`normalization-cli-smoke/` verifies the final module's executable CLI separately.

Comparisons:

- `normalization-synthetic-v2/normalized-side-by-side.png`: all cases, with
  rejected cases explicitly marked and no invented normalized output.
- `normalization-synthetic-v2/<case>/comparison.png`: original vs normalized.
- Per-case original bytes, boundary, perspective/orientation probes, final
  `normalized.png` and `normalization.json`.

Only the synthetic montage was opened in assistant-visible image tools. Real
sources and diagnostics remained private. Real transformed-variation consistency
is **unmeasured** because neither real baseline can be physically normalized.
No copied/transformed source-file rectangle is substituted for a verified card
plane.

## Reproducible commands

From the repository root, using the existing environment and Tesseract:

```powershell
$env:TESSERACT_CMD = 'C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.image_normalization `
  --image 'C:\Users\r.rayatnia\Downloads\CarOcr\rear.jpg' `
  --config docs/quality/normalization-provisional-config.json `
  --output 'C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-normalization-new-run'
```

Use a **new output directory** on every execution. Success exits 0; explicit
rejection exits 2 and does not create `normalized.png`.

Reproduce the synthetic experiment without rewriting fixtures:

```powershell
.\.venv312\Scripts\python.exe -B -m tests.normalization_benchmark `
  --output docs/quality/normalization-reproduction-new
```

Only if generating a new dataset into a fresh path:

```powershell
.\.venv312\Scripts\python.exe -B -m tests.normalization_benchmark `
  --build --dataset tests/fixtures/normalization-new
```

## Existing annotation tool — normalized ROI-only workflow

The default in `docs/tools/annotate-card.html` is now **Input is a CLI-normalized
PNG: ROI-only mode**. Geometry controls are hidden/disabled. A normalized PNG is
displayed unchanged, without another warp, rotation or crop. Selecting a PNG in
this mode is a declaration that the user chose the normalizer's output, not proof
that an arbitrary PNG was normalized. The operational stage never trusts that
UI declaration to skip normalization.

After an approved normalized real reference exists:

1. Open `docs/tools/annotate-card.html`.
2. Leave ROI-only mode enabled and select the successful CLI's `normalized.png`.
3. Approve its reading orientation/content alignment visually. If wrong, stop;
   do not repair it with legacy manual geometry.
4. Select each field identifier, draw/move/resize its value ROI, and preview the
   crop/contact sheet. No real ROIs are defined by this task.
5. Verify the retained regions and export `normalized-card-rois.json` into the
   approved private directory. Import requires the same normalized source hash
   and image dimensions; it never re-warps the image.

Export schema: `normalized-card-rois/1`, coordinate frame
`normalized_card_pixel_edges`, normalized-image SHA-256, `imageSize`, side and
normalized field regions. No corners, pose override or perspective parameters.
Map future ROI positions back to the original with the normalizer's
`normalizedToOriginal` transform. Keep the same configuration/version for
reference and operational captures.

Browser verification on a **synthetic CLI output** passed **18/18** ROI-only
checks, including unchanged preview pixels, no geometry requirement, crop
dimensions, coordinate export/import, size/hash-frame guards and raw-JPEG
rejection. The earlier **44/44** legacy checks were rerun successfully after the
UI change. Harnesses: `docs/tools/normalized-roi-checks.js` and
`docs/tools/annotation-tool-checks.js`. Coordinate tests use DOM pointer events
with capture shimmed, not independent recognition evidence.

For a synthetic demonstration only, the exact executable output is:

`C:\Users\r.rayatnia\Downloads\Projects\PyProjects\CarOCR\docs\quality\normalization-cli-smoke\normalized.png`

**This is not the rear real-card reference.**

## Real reference paths and remaining blocker

Approved final private diagnostics:

- Rear:
  `C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-normalization-final-20261206\`
- Front: sibling `front-normalization-final-20261206\`.

Each includes the original bytes, decoded original, `comparison.png` with an
explicit rejected panel, and `normalization.json`. Earlier attempts are preserved
in sibling `rear-normalization-20261206/` and `front-normalization-20261206/`.

**Exact normalized rear-reference path: unavailable — no such image exists
because normalization was rejected.** Do not invent that artifact or proceed to
real ROI definition/extraction.

To unblock without manual geometry: authorize a new near-frontal rear capture
showing the entire physical card and visible external background around all four
edges/corners. No other existing sample-folder file was opened or is implicitly
authorized. More general backgrounds and arbitrary real perspective will need
further approved boundary/aspect work, not silently weakened thresholds.

## Failure cases and limits

- Uniform/low-contrast or nonuniform/textured borders, absent physical edge
  evidence, clipped edges, multiple components, sparse printed frames,
  insufficient/curved edges, unsafe intersections.
- Missing/ambiguous orientation labels or incompatible frontal aspect.
- Unknown physical ratio with perspective, excessive known-ratio foreshortening,
  incompatible provisional canvas fit.
- Rounded cards, glare, occlusion, shadows and clutter are not comprehensively
  evaluated. The bounded contrast detector is not a general learned detector.
- A complete-looking rectangle cannot prove that a digitally cropped/reframed
  card contains all original content. This stage does not prove semantic
  completeness or template identity, especially after artificial border addition.
- No real field coordinates, OCR improvements, template registration, validation
  policy changes, dependency installs, commits or pushes were performed.

## Regression record

`tests/test_normalization.py` adds nine geometry/failure/provenance unit tests;
pose doubles are labeled as doubles, while the separate 20-case benchmark uses
actual installed Tesseract. Full-suite outcomes are recorded in the implementation
status task after execution.

Final executed full suite: **87 run, 86 passed, 1 POSIX-only skip**, 92.004 seconds,
with actual Tesseract enabled:

```powershell
$env:RUN_REAL_OCR = '1'
$env:SYNTHETIC_FONT = 'C:\Windows\Fonts\arial.ttf'
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -q
```

Machine-readable evidence: `normalization-verification.json`.

The first full run caught an implementation naming collision with the existing
text-normalization module. The image implementation was moved to
`image_normalization.py` and the existing `normalization.py` restored exactly;
all 23 frozen V2 source hashes match. No recognition/normalization policies remain
changed. Existing geometry fixture freeze: 18/18 match; new normalization fixture
freeze: 21/21 match. Real-card accuracy, calibration, physical dimensions and
production readiness remain unverified.
