# Real reference annotation and visual approval

**Workflow update:** the current task replaces manual reference geometry with
automatic normalization. See [`AUTOMATIC-NORMALIZATION.md`](AUTOMATIC-NORMALIZATION.md).
The manual-corner instructions below are historical/legacy mode only; they are
not a workaround for a rejected normalization.

## Status

**Tool verification complete in the attached Chromium; real template pending
owner annotation and visual approval.** Do not use the synthetic serialization
example as an Iranian card layout. No operational registry, OCR engine,
acceptance policy or frozen V2 baseline was changed.

The browser loaded local synthetic images, and 44 deterministic checks passed:
corners, zoom/pan, perspective/canonical previews, ROI drawing/movement/resizing,
field/profile selection, editing, import/export, different source resolution,
rotation pixels and normalized coordinates at 90/180/270 degrees, CSS resizing
and scrolling. Native browser clicks/drags separately exercised canvas corner
selection/adjustment and ROI drawing/movement/resizing. Trusted pointer down/up
and capture release were observed.

Native downloads completed (annotation 1,053 bytes; draft configuration 1,406
bytes). The actual downloaded annotation was reimported through the file input
and correctly cleared verification. Captured requests were local HTML/JavaScript
only, with no HTTP/HTTPS requests and no production console errors.

Evidence: `annotation-tool-browser-results.json`; repeatable coordinate checks:
`../tools/annotation-tool-checks.js`. Load only
`tests/fixtures/geometry_audit/back-perspective.png` when running those checks.
Pointer-coordinate assertions use DOM events with only capture shimmed; these
are distinguished from the separate native browser pointer tests. This is not
cross-browser/touch-device certification.

### Fixes

- Added zoom, pan, draggable/numeric corner editing, ROI movement/resizing,
  explicit profiles, normalized-coordinate editing and JSON import.
- Fixed destination pixel-center sampling during perspective preview.
- Matched preview overlay/crop pixel rounding to the CLI's Python ties-to-even
  convention; rejected regions that round to empty crops.
- Geometry edits discard stale regions; source changes/failed decoding clear old
  state. Imports are source-hash/frame-bound, validate geometry and always clear
  verification. Unverified exports are refused.
- Fixed native outside-canvas release leaving a ghost edit: avoid unnecessary
  canvas dimension resets, handle lost capture and window-level release.
- Added local approval previews, individual PNG save links and a contact sheet.
- Removed free-form field-value entry. Template serialization copies only
  allowlisted printed labels, normalized regions and profiles, never OCR, values,
  source filenames or source hashes.

## Exact owner workflow — back first

1. Open `docs/tools/annotate-card.html` directly in a local browser. Keep
   `annotate-card.js` beside it. No server, installation or internet is needed.
   The tab is available in this session; it is deliberately not preloaded with a
   real image by browser automation.
2. Select **only**
   `C:\Users\r.rayatnia\Downloads\CarOcr\rear.jpg` in **Local image**.
   The real image must remain local; do not attach it to the conversation or
   copy it into this repository.
3. Keep **Side = Back**. Set a non-personal template ID/version, e.g.
   `iran-vehicle-back-reference-v1` / `1`. This name does not assert an official
   card version or establish identity.
4. Click the four actual visible physical corners clockwise, starting with
   displayed top-left. Zoom for precision; drag handles or use Corner/X/Y/Apply.
   **Do not assume the image bounds are physical corners.** If a physical corner
   is absent or uncertain, stop rather than certify it.
5. Set plane width/height and CCW rotation, then **Rectify / canonical preview**.
   Plane dimensions are an owner-chosen reference frame, not official geometry.
   Verify aspect ratio and alignment visually; do not claim a physically known
   aspect ratio unless independently established. Rotation is applied after
   perspective correction. Changing dimensions/rotation clears old ROIs.
6. Select each field and draw a tight **Value** ROI around only its actual
   content, retaining all visible strokes/dots. Use this order:

   | Identifier | Printed label | Initial profile |
   |---|---|---|
   | usage | کاربری | text |
   | system | سیستم | text |
   | type | تیپ | text |
   | model_year | مدل | digits |
   | capacity | ظرفیت | digits |
   | fuel_type | نوع سوخت | text |
   | color | رنگ | text |
   | engine_number | شماره موتور | latin |
   | chassis_number | شماره شاسی | latin |

   Profile defaults are editable proposals, not observations about actual values.
   Add `body_number` / `serial_number` **only at independently verified visible
   positions**; do not infer rows or assign both to the same uncertain label.
   Missing/uncertain fields must remain unannotated and reported as blockers.
7. Optionally select **Label** and draw its separate printed-label ROI. Mark
   **Use selected label ROI as a registration landmark** only for non-personal,
   verified static printing whose exact wording matches the displayed text.
   If wording differs, leave it unselected rather than asserting an exact anchor.
   No landmarks or field boxes are prefilled. Future
   registration needs spatially well-conditioned landmarks and independent
   identity evidence; several collinear row labels do not establish a safe
   homography.
8. Use **Edit** to move boxes or resize corner handles; normalized X0/Y0/X1/Y1
   allow precise correction. **Pan** or Alt-drag moves only the viewport.
   **Edit source corners** returns to the source view; re-rectifying discards
   existing regions. Finish source geometry before annotating all fields.
9. After checking side, corners, orientation, alignment and every retained ROI,
   tick verification. Click **Generate local approval previews**.
   Review original/verified boundary/perspective/orientation/manual alignment/
   overlay, every individual crop and the field contact sheet.
   These boundaries/alignment are **manual reference results**, not automatic
   detections. No business values are accepted.
10. Save the private annotation as:
    `C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-reference.geometry.v1.json`.
    Click **Export unapproved template definition** and save beside it as
    `rear-template-definition.v1.draft.json`. Save preview PNGs under that approved
    private root as well. If the browser's download location is elsewhere, move
    the files into that private root; never Git.
11. To resume, load the same source file, then use **Import annotation JSON**.
    SHA-256 must match. Verification intentionally clears; review again.
12. Tell the assistant **only the saved annotation path and which views you
    approve or need changed**. Do not paste field values or sensitive screenshots.
    Stop here for the visual approval checkpoint. Do not finalize the draft.

Repeat for `front.jpg` only after the back workflow is satisfactory; no other
files in that sample folder are authorized.

## Export contract and current gate

`manual-card-geometry/1` is private, source-bound and records corners in
EXIF-corrected continuous pixel-edge coordinates, pre-rotation plane size,
orientation, side and normalized ROIs in the oriented canonical frame.

`real-template-definition/1` is a **draft-definition format**, not the existing
operational `template-registry/1`. It contains:

- ID/version/side, canonical dimensions/aspect ratio;
- explicitly selected non-personal printed-label landmark positions/regions;
- normalized field value ROIs, optional label ROIs, field-specific profiles;
- unchanged `fas+eng`, PSM 6 recognition settings;
- `pending_owner_visual_approval` and `automaticRegistrationEnabled: false`.

The committed `annotation-tool-synthetic-template-export.json` reproduces the
browser's synthetic test export. Its arbitrary UI-test boxes and single landmark
are **not a real template or an adequate registration definition**. No real
configuration can honestly be exported until the owner defines actual regions.
Incomplete draft exports are allowed for review, not runtime admission.

After visual approval, translate only verified static structure into an
operational template; preserve exact identity checks, ambiguity/partial-capture
rejection and uncalibrated confidence. Manual annotation is **template definition
only**, not an intended per-submission requirement.

## Private CLI outputs

Fresh diagnostics were generated locally for only the two approved sources:

- `geometry-debug-20261202\rear-template-review-20261205\`
- `geometry-debug-20261202\front-template-review-20261205\`

Both still safely abstain with `background_or_tight_crop_ambiguous`. They contain
the original plus explicitly marked unavailable stages, no invented crops, and
`contactSheet: unavailable_no_registered_fields`. They do not prove incomplete
captures; owner corner verification is the missing evidence.

Once the annotation is saved, generate fresh private CLI outputs (never overwrite
previous measured outputs):

```powershell
$env:TESSERACT_CMD = 'C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.localization_audit `
  --image 'C:\Users\r.rayatnia\Downloads\CarOcr\rear.jpg' `
  --manual 'C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-reference.geometry.v1.json' `
  --output 'C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-owner-review-v1'
```

Registered output includes six numbered stages, `fields/*.png`,
`07-field-contact-sheet.png` and transformation metadata. Source-bound manual
annotations do not establish automatic template identity.

## Automatic registration: explicitly pending

No manually verified real reference currently exists. Accordingly no automatic
real registration implementation or transformed-reference test is claimed.
After reference approval, test 90/180/270 rotations, margins, resolution, skew,
perspective and placement as **same-reference robustness**, plus partial captures
and unsupported identities as rejection tests. Frozen synthetic tests are separate.
Other authorized independent same-template cards are still required to evaluate
generalization; transformed copies are not independent real validation samples.
Do not open other existing sample-folder images without new explicit authorization.

## Regression and blockers

Full actual-Tesseract suite rerun: **78 run, 77 passed, 1 POSIX-only skip**,
82.004 seconds in the final run. First run had a Windows socket abort in the existing Swagger auth
test; the successful rerun does not erase that intermittent failure. No runtime
or Swagger code was changed. Hash verification is reported in the status task.

Outstanding: owner corners/side/orientation/canonical alignment and value regions;
real body/serial semantics/positions; adequate non-personal identity/registration
landmarks; visual crop approval; operational real registry conversion; automatic
registration tests; independent authorized validation cards; real accuracy and
confidence calibration. **Stop for owner annotation/visual approval.**
