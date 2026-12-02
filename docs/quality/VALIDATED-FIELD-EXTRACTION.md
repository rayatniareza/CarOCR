# Executable field extraction — current boundary

The local service now implements ROI extraction, not just full-image OCR.
This is a **synthetic development slice**, not support for an official Iranian
card generation. No real template or real-card accuracy is claimed.

## What executes

`pipeline.py` retains diagnostic OCR, detects a registered template/actual side,
rectifies its geometry, checks label locations, recognizes each value ROI twice,
normalizes each candidate, applies independent validation, and computes explicit
acceptance/review decisions. Both existing JSON and multipart API transports use
this pipeline and persist immutable results.

- `templates.py` loads trusted, bounded JSON registries; no templates are
  assumed by default. `templates/synthetic-v1.json` is opt-in and visibly synthetic.
- `geometry.py` computes projective mappings, including rotation, from four
  known landmarks. Degenerate, clipped, undersized, nonconvex and ambiguous
  configurations abstain. Synthetic-only colored markers are not official-card
  assumptions. Approved real registries can instead use four unique OCR text
  anchors; cardinal rotation probes and exact identification anchors are supported.
  Detection is landmark-based, not a general learned card-boundary detector.
- `extraction.py` uses original bordered crops and gray/resized/autocontrasted
  crops, PSM 7/13, Persian/English or English-only profiles, and optional character
  restrictions. The unrestricted primary is retained even when a restricted
  secondary candidate looks more structurally valid. Two strategies using one
  model are **not independent recognition engines or calibrated confidence**.
- `normalization.py` versions NFKC, separate Persian/Arabic digit canonicalization,
  whitespace, Persian letter variants, ASCII identifier casing, and optional
  exact versioned vocabulary mappings. Identifier punctuation/interior spaces
  and ambiguous glyphs are not silently erased/repaired. Unknown aliases are not
  fuzzily coerced into a vocabulary entry.
- `validation.py` separates structural checks, semantic plausibility and
  cross-document consistency. Authority/registry verification is always `not_run`.

The common ten-digit personal-ID mod-11 algorithm is implemented **only under
an explicit personal-ID rule**, not for an unidentified organization/national-ID
label. VIN validation checks 17-character structure; North-American check-digit
validation is optional, not imposed globally. The plate grammar is an explicitly
synthetic civilian subset, not all Iranian plate categories. Plate components
preserve the displayed text and whole-field provenance; component boxes are not
invented. Calendar/range, vocabularies, system/type pairs and manufacturer regex
rules require explicit template configuration/source. No real manufacturer
patterns or official vocabularies were supplied. Capacity units/meaning remain
unconfirmed and semantic validation abstains.

## Field contract and policy

The response stays `schemaVersion: vehicle-card/1` with additive properties and
`pipelineVersion: local-slice/2`. Existing uploads, GET/DELETE, old saved snapshots
and raw diagnostic evidence are preserved; no migration is performed.

`fields` is the primary structured view. `normalizedCandidate` is **not** a
business value. Consumers must use nullable `acceptedValue` / `acceptedFields`.

- `status`: `accepted`, `uncertain`, `invalid`, `missing`, `not_submitted`.
- `valueState`: `accepted`, `unverified_candidate`, `invalid`, `unavailable`.
- `reviewStatus` and `reviewReasons` are independent of recognition availability.
- A blank recognized ROI is `missing`/`no_text_observed`, **not proof that the
  physical card lacks the field**; it still needs review. Worker/OCR failures are
  `uncertain`/`unreadable`, never a confident missing value.
- Only synthetic `usage`, `fuel_type`, `color` may auto-accept with label evidence,
  complete passing configured rules, strategy agreement and no warnings.
  Their scope is `synthetic_transcription_only`.
- All real-template outputs and high-impact fields require review until approved
  policies/calibration exist. Raw engine scores never determine acceptance.
- Repeated fields are compared without overwriting observations; conflict removes
  acceptance from every affected observation. VIN/chassis equivalence is never
  assumed. Unsupported or ambiguous layouts produce no accepted fields.

Evidence includes source/submitted sides, normalized ROI, template pixel box,
polygon in the EXIF-corrected canonical image, template/registry digest, homography,
label tokens, every raw OCR candidate/TSV/token score, OCR profile, crop transform,
normalization operations, versioned checks and review reasons. Original images
and derived crops remain in-memory only. This milestone does not add a review-event
API or legal/ownership verification.

## Run on synthetic images

From the repository root in PowerShell, use your **actual installed paths**:

```powershell
$env:TESSERACT_CMD = "D:\your-install\tesseract.exe"
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
Test-Path $env:TESSERACT_CMD
Test-Path $env:SYNTHETIC_FONT
& $env:TESSERACT_CMD --version
& $env:TESSERACT_CMD --list-langs
# Must include fas and eng; use OCR_TESSDATA / --tessdata if needed.

.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
```

Executable precedence is explicit `--tesseract` / constructor argument,
`TESSERACT_CMD`, legacy `TESSERACT_EXECUTABLE`, then `tesseract` on PATH.
Setting `TESSERACT_CMD` does not modify PATH or system configuration.

`tests/test_extraction.py::ActualOcrIntegrationTests` executes real Tesseract over
all rendered cases and evaluates structured fields. Without configured resources
it explicitly skips; the annotation double used by contract tests is not a fallback
for this test.

Twelve rendered fixtures and resolved ground truth are available at
`tests/fixtures/synthetic/rendered/`. To reproduce them in a **new directory**:

```powershell
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.synthetic `
  --font $env:SYNTHETIC_FONT --output tests/fixtures/synthetic/rendered-new
```

The editable source annotations are `tests/fixtures/synthetic/annotations.json`.
They explicitly label synthetic IDs, both scripts/digit sets, missing text,
wrong labels, structurally valid-but-unverified identifiers, invalid checksums,
ambiguous glyphs, low quality, rotation, perspective and unsupported layouts.
All perturbations retain their base card group; this is a development set, not
a held-out accuracy/calibration set.

Run the before/after evaluation:

```powershell
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.evaluation `
  --dataset tests/fixtures/synthetic/rendered/annotations.json `
  --templates vehicle_ocr/templates/synthetic-v1.json `
  --tesseract $env:TESSERACT_CMD `
  --output-dir "$env:LOCALAPPDATA\CarOCR-synthetic-evaluation-new"
```

The parent output directory must exist; the service creates the final private
directory. It refuses to overwrite an existing report. `evaluation.json` contains
before/after snapshots, expected/extracted/accepted values **for each field**,
incorrect accepted outputs, exact match, CER, assignment-confirmed extraction
coverage, candidate/accepted coverage, validation pass and manual review rates.
False acceptance is wrong accepted values / scored accepted values, and is
undefined (`null`) with no accepted values, never a claimed zero. Rates include
denominators and descriptive Wilson intervals; CER has edit/reference counts.
Dependent synthetic captures do not establish population confidence bounds.

Before uses the current pipeline with an empty registry (diagnostic-only
behavior), not a manufactured OCR benchmark. After enables the synthetic registry.
Unsupported/low-quality cases remain in metrics rather than being silently dropped.
Absent/unscorable annotations have separate denominators. No thresholds are tuned
on a held-out test set here.

Start the API with opt-in synthetic extraction (same existing token setup):

```powershell
.\.venv312\Scripts\python.exe -m vehicle_ocr.api `
  --tesseract $env:TESSERACT_CMD `
  --templates vehicle_ocr/templates/synthetic-v1.json `
  --data-dir "$env:LOCALAPPDATA\CarOCR-results"
```

## Registering an approved real template

Do not rename a synthetic template to claim real-card support. In approved,
restricted local storage, create a registry using the same JSON schema:

1. Assign an actual layout/generation/version ID, `kind: real`, `side`, `source`
   and `approvedReference` identifying approved sample/domain provenance.
2. Measure a canonical raster size, four noncollinear, unique printed text
   landmarks in clockwise order, their normalized centers, and exact
   identification anchors/regions. Use `alignment.kind: text_anchors`.
3. Measure `[x0,y0,x1,y1]` field and label regions on the rectified plane; retain
   the stable field keys, literal label text and one supported OCR profile.
4. Configure only documented validation assumptions. Provide calendar/ranges,
   sourced vocabularies, optional versioned exact mappings, and template-scoped
   manufacturer patterns only where domain documentation supports their scope.
   Patterns support a fixed-width subset (literal identifiers, ASCII character
   classes, `\d`/`\w`, fixed `{n}` repeats); variable/nested repeats and alternatives
   are rejected to avoid regex resource-exhaustion. The registry is operator-trusted
   configuration: patterns must still be reviewed;
   never accept registry/regex input from upload clients.
5. Test approved annotated front/back/paired captures, rotations/perspective,
   unsupported versions and label collisions before declaring support. Generic
   text anchors can abstain if printed landmarks cannot be uniquely recognized;
   a new detector family may require separately approved engineering.

For approved local samples, use the rendered manifest structure but change
`scope` to `approved_local_samples`, add `approvedReference`, and provide
adjudicated visible field transcriptions/canonical values, boxes, visibility,
group IDs and split provenance. Relative image paths must stay under the approved
dataset root. Evaluate with the same CLI and a private output directory; its
row details and snapshots contain sensitive information and must not enter Git.

## Actual verification and blockers

Current measured results are in
[`SYNTHETIC-ACTUAL-OCR-REPORT.md`](SYNTHETIC-ACTUAL-OCR-REPORT.md) and
`synthetic-actual-ocr-evaluation.json`. Actual Tesseract now ran on all twelve
stored synthetic images: 77/110 exact, 18/18 accepted correct, 93/111 review.
The prior `synthetic-validation-report.json` is retained as a historical
pre-execution blocker record, not the current result. See also
`tasks/002-implementation-status.md`.
`synthetic-contract-example.json` contains a full before/after structured snapshot
and per-field expected/observed contract values with recognition evidence. Its
recognizer is explicitly **`annotation-double`**, not Tesseract. It demonstrates
the executable contract and must not be used as an OCR accuracy report.

On the `back-clean` contract fixture, all eleven annotated strings reached the
correct stable keys. `usage`, `fuel_type`, `color` were accepted only in the
synthetic transcription scope. System/type/year remained unverified candidates;
capacity semantics and engine/chassis/body/serial manufacturer rules remained
indeterminate and required review. Front-side mapping, personal-ID checksum,
VIN structure, plate components, and invalid-value decisions were exercised
separately. These are **contract/validator results with mocked recognition**.

False-acceptance tests are also separated: policy tests hold structurally valid
but wrong/unverified identifiers for review; a metrics unit test deliberately
injects one wrong accepted value and verifies it is counted as 1/1, not hidden
among rejected candidates. Neither is a measured OCR false-acceptance rate.

The earlier executable blocker was resolved by the user's authorized per-user
installation. Tesseract v5.4.0.20240606 and `fas`/`eng` were verified directly.
All three formerly skipped OCR integrations passed; the remaining skip is
POSIX-only. Final full suite: 57 passed, 0 failed, 1 skipped. No software was
installed and no system PATH/persistent configuration changed.

Real Iranian templates, real-card accuracy, confidence calibration and production
readiness remain blocked pending approved samples, ground truth, domain references,
calibration and security gates. Synthetic fixtures cannot resolve those blockers.

## Public implementation references

- Tesseract: [quality, segmentation and whitelist guidance](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html).
- Pillow: [text direction and RAQM requirements](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.text).
- Windows: [DrawTextW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-drawtextw).
- VIN jurisdiction boundary: [49 CFR 565.15](https://www.ecfr.gov/current/title-49/section-565.15)
  documents US VIN/check-digit requirements, not universal Iranian-card semantics.
