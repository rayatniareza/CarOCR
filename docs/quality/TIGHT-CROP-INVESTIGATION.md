# Tight-crop investigation

## Acceptance protocol

Investigate the two approved source files before requesting any other image.
Surrounding background along all four sides must not be a universal requirement.
However, image dimensions, readable labels and an empty-looking border alone do
not prove complete physical card boundaries.

Before implementation, define these regression checks:

- Preserve the existing external-background path and all frozen V1/V2 hashes.
- A complete tightly framed rounded card may be accepted using four observed
  corner outlines whose independently fitted extrema establish all physical
  edges within the capture, even with no surrounding side margins.
- Reject rounded cards cut through any physical edge, malformed/inconsistent
  corner outlines, internal printed frames and blank rectangular captures.
- Complete rectangular full-bleed images with no independent physical-outline
  evidence remain ambiguous, not automatically complete or incomplete.
- Keep original bytes and forward/inverse transforms, unchanged OCR settings/
  orientation thresholds, no field ROIs or business policy changes.
- On the real files, record dimensions/aspect, cardinal orientation evidence,
  frame and edge-derived boundary candidates, corner/edge proximity, potential
  clipping signals and a specific reason per rejected candidate.
- Save sensitive overlays/corner enlargements/contact diagnostics only under the
  approved private output root. Return only non-identifying geometric summaries.

Actual measurements, outputs and the final outcome will follow after execution.

## Outcome

The normalizer now accepts a supported tightly cropped card **without surrounding
side margins** when four observed rounded-corner arcs independently establish its
full extents. It does not merely substitute image bounds after background
detection fails.

**The two approved real references remain completeness-unverified. Neither is
proved incomplete; neither can yet be certified as a complete tight crop.
No normalized rear-reference image was produced.** Stop before real field ROI
definition/extraction.

## Implementation and safeguards

- `vehicle_ocr/tight_crop.py`: simple four-corner silhouette/circle fits, with
  independent opposing-side extent agreement, consistent radii, straight-side
  material continuity and in-frame extrema.
- `image_normalization.card_boundary` retains the existing external-background
  path first; the new outline path is a fallback. Normalization version is
  `card-normalization/2`. It reuses existing rectification/transforms.
- Complete tight outline: at least eight observed arc points per corner,
  adequate curvature, ≤ .7 px radial residual, radii agreement within 15%,
  opposing inferred sides within 1.5 px, and continuous material support ≥ 90%.
  Extrema outside the capture by more than .75 px reject; the .75 px allowance
  is explicit subpixel boundary uncertainty, not padding or reconstruction.
- Image boundaries may serve as the physical extents only when they agree with
  this independently observed outline within that subpixel tolerance.
  Insets established by arcs are recorded, not silently replaced with file bounds.
- This is a bounded near-frontal, near-axis-aligned rounded-outline model, not
  general template identity or semantic completeness verification. Printed frames,
  inconsistent corners and unsupported clipping reject. A fabricated/reframed
  image may mimic physical material: no authenticity guarantee is claimed.
- Entirely rectangular full-bleed images with no observed physical outline or
  trusted complete-crop provenance remain ambiguous. Renderer knowledge in a test
  cannot be treated as evidence available to the production algorithm.
- Existing orientation vote calculation was factored into `orientation_probes`
  for diagnostics. Tesseract/model/settings, matching rules, ≥3-label minimum and
  ≥2-label winning margin are unchanged. No field coordinates/values are consulted.

## Real reference investigation

Only the expressly authorized `rear.jpg` and `front.jpg` were read. Both are
1031×629 pixels, default EXIF display orientation 1, image aspect **1.639110**.
Neither source contains an EXIF payload or explicit geometric/crop tags. This is a file
aspect, **not verified physical dimensions**.

Both have four distinct static-label matches at 0° CCW and zero at 90°, 180° and
270°, admissible under the unchanged orientation policy. Reading direction is
therefore not the blocker.

### Candidate disposition

| Candidate | Rear evidence / reason | Front evidence / reason |
|---|---|---|
| Existing external-background quadrilateral | Perimeter does not establish one uniform outside region; rejected | Same |
| Four physical rounded corners | Corner patch variation reaches 53.90 intensity units; disagreement between corner estimates 42.78. Four-corner outline cannot be independently established | Corresponding maxima 40.41 / 34.00; same missing evidence |
| Entire image rectangle | File dimensions and upright text do not distinguish a complete crop from cropped-away physical extent; no independent complete-crop provenance | Same |
| Strongest near-perimeter gradient rectangle | Vertical support 100% / 99.8%, but top/bottom only 29.2% / 72.5%; no supported closed physical outline | Vertical support 100% / 100%, top/bottom 53.4% / 52.4%; same |
| Slanted perimeter proposal | Bounded ±6° search still chooses horizontal/vertical lines; does not recover supported top/bottom physical edges | Same |

Gradient support is the fraction of the **central 84% span** with a two-pixel
grayscale derivative ≥14 after .8-pixel Gaussian smoothing. It is a diagnostic
measurement, not a real-card confidence score. High-support lines can be printing
or artwork rather than material edges. The slanted search uses .5-degree and
two-pixel offset steps; it is not an exhaustive detector.

Closest strong proposals are only **1–2 pixels from some file edges** on the
rear, and **2–16 pixels** on the front.
A file-edge transition cannot observe what lies beyond the capture. Cropping to
these proposals would not establish whether complete physical card corners were
retained.

### Missing/clipped content: what is and is not established

- Dark-stroke edge-contact screening finds only one dark top-edge pixel in the
  rear, and none on its other edges; none on any front edge. There is **no
  conclusive dark-glyph clipping signal** in this simple screen.
- Absence of such contact does not prove completeness: physical margins,
  pale printing or content outside the capture need not leave dark edge strokes.
- The corner patches fail to establish a common outside surface for four
  independently fitted arcs. That is a limitation of available reliable outline
  evidence, **not proof that those physical corners are missing**.
- Consequently the measured images are compatible with a pre-cropped complete
  card **or** an incomplete crop. Neither aspect ratio nor readable labels resolves
  the unobserved extent. No genuine missing field/content is inferred.

These are machine-measured visual signals, not a claim of human visual
certification. Raw real images/corner views were not opened through
assistant-facing image/browser tools. Their sensitive visual evidence is supplied
locally for owner inspection, not copied into Git or the conversation.

## Private visual diagnostics

Final rear output:

`C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-tight-crop-audit-20261206-v3\index.html`

Final front output: sibling
`front-tight-crop-audit-20261206-v3\index.html`.

Open these files **locally**, not through an external image-hosting service.
Each includes:

- Original bytes and `01-original.png`.
- `02-boundary-candidates.png`: blue file frame, orange axis-gradient proposal,
  magenta bounded slanted-line proposal; all uncertified candidates labeled.
- `03-edge-map.png`: original edge detail, potentially sensitive.
- `04-corner-evidence.png`: enlarged actual corner patches.
- `05-perimeter-evidence.png`: actual edge strips; inspect whether material edges
  or content continue beyond the frame.
- `06-edge-support-profiles.png`: horizontal/vertical support and reference level.
- `07-candidate-rejection-reasons.png`: per-candidate rejection reason sheet.
- `diagnostic.json`: full candidate coordinates, edge proximity, corner variation,
  raw-frame orientation votes and clipping-screen interpretation.
- `normalization.json` and `comparison.png`, explicitly rejected; **no
  `normalized.png` exists**.

Earlier private attempts without the slanted/reason-sheet additions remain
preserved in sibling folders. None contains field ROIs.

## Verification

Executed:

- Focused geometry/tight-crop unit suite: **15/15 passed**. An initial run had one
  assertion mismatch because a fully cropped corner correctly failed for lack of
  independent contrast rather than an arc-specific reason; expected rejection
  categories were corrected, not production admission thresholds.
- Actual-Tesseract zero-margin benchmark:
  **6/6 complete rounded captures normalized**, including 0/90/180/270°, half
  resolution and JPEG; **5/5 genuinely clipped variants rejected**; **2/2
  unproven rectangular cases rejected**. The latter include one known-complete
  renderer card whose physical extent cannot be inferred from its pixels.
- Independent renderer-point deviation: **.1214 px maximum**, synthetic only.
- Existing 20-case normalization benchmark rerun unchanged:
  **16/16** valid normalized, **4/4** invalid/incompatible rejected; printed-label
  centroid displacement **.075 px mean / .846 px max**.
- Full actual-Tesseract suite: **93 run, 92 passed, 1 POSIX-only skip**,
  **98.089 seconds**.
- SHA-256 verification: **23 frozen V2 source files**, **18 existing geometry
  fixture files**, **21 existing normalization fixture files**, zero mismatches.

Artifacts: `docs/quality/tight-crop-synthetic-v1/` and
`docs/quality/normalization-synthetic-v3-tight-crop/`. These are synthetic only,
not independent real-card validation or accuracy measurements.
Machine-readable summary: `tight-crop-verification.json`.

Reproduce:

```powershell
$env:TESSERACT_CMD = 'C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.boundary_audit `
  --image 'C:\Users\r.rayatnia\Downloads\CarOcr\rear.jpg' `
  --output 'C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-tight-crop-new'
.\.venv312\Scripts\python.exe -B -m tests.tight_crop_benchmark `
  --output docs/quality/tight-crop-reproduction-new
```

Use fresh output paths. The audit command writes diagnostics even on rejection;
consult `normalizationStatus` rather than treating audit completion as normalized
image success.

## Evidence-based blocker and next input

The blocker is **unverified physical extent**, not simply absence of surrounding
background, reading direction, OCR value quality or output-size requirements.
The current images are not declared incomplete. However, normalizing their
entire rectangles as complete cards would still be an unsupported assumption.

After review of the private evidence, a new reference capture is required to
resolve this ambiguity: please explicitly authorize a near-frontal rear image
that retains the whole physical card outline. Visible external margins are one
way to provide that evidence; a tight crop with all physical corner outlines
observable is another. No manual corner selection, crop, rotation, field ROIs or
new processing service is requested.

No additional sample files were opened, dependencies installed, business
validation/acceptance rules changed, commits made or pushes attempted.
