# Actual local OCR evaluation — synthetic development fixtures

## Business conclusion

The local pipeline now demonstrably extracts and validates structured fields
using **actual Tesseract**, but it is not reliable enough for unattended vehicle
card processing. On twelve synthetic captures, field exact match is **70.0%**,
only **16.4%** of present fields are accepted, and **83.8%** of all annotated
field observations still need review. The accepted subset is correct here, but
contains only usage/fuel/color, not critical identifiers.

**This is not real-card accuracy or production readiness.** The twelve captures
come from only three synthetic groups; repeated/perturbed captures are dependent,
and this is development data, not a held-out benchmark.

## Execution and provenance

- Executed the specifically authorized local executable through `TESSERACT_CMD`:
  `C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`.
- Version: **Tesseract v5.4.0.20240606**, Leptonica 1.84.1.
- Available models: **eng, fas, osd**; recognition uses `fas` and/or `eng`.
- Dataset: `synthetic-vehicle-fields/1`; all twelve stored rendered PNGs evaluated.
- Main measurement contains **no mocked recognition**. Model hashes, registry
  digest, annotation/image hashes, all native OCR candidates and processing
  snapshots are in [`synthetic-actual-ocr-evaluation.json`](synthetic-actual-ocr-evaluation.json).
- Exact error attribution for every miss is in
  [`synthetic-actual-ocr-failures.json`](synthetic-actual-ocr-failures.json).
- No extraction templates, OCR profiles, normalization or acceptance rules were
  tuned/changed to improve this measurement. The only executable change was
  adding explicit `acceptedFieldPrecision` to the evaluator and its unit checks.
- No private images were searched/read, no external processing was used, and no
  installation, system PATH change or persistent system configuration change occurred.
  `TESSERACT_CMD` was configured in each execution process.

## Before/after comparison

“Before” runs the diagnostic-only configuration with an empty registry on the
same images. Raw OCR is available, but structured fields are not assigned.
It is **not** a claim that raw Tesseract character accuracy was zero.

There are 111 annotated field observations: 110 present strings and one genuinely
blank serial-number ROI. Not-submitted opposite-side fields are excluded.
Unsupported/low-quality cases remain in the main denominators.

| Metric | Before | After |
|---|---:|---:|
| Assignment-confirmed field exact match | 0/110 — 0% | **77/110 — 70.0%** |
| Candidate text exact match, ignoring assignment gate | 0/110 | 78/110 — 70.9% |
| Character error rate, including abstentions as empty output | 749/749 — 100% | 164/749 — 21.9% |
| Extraction coverage: nonempty, assigned candidate | 0/110 — 0% | **85/110 — 77.3%** |
| Accepted coverage | 0/110 — 0% | 18/110 — 16.4% |
| Accepted-field precision | Undefined: no acceptance | **18/18 — 100%** |
| False acceptance: wrong accepted / all accepted | Undefined: no acceptance | **0/18 — 0% observed** |
| Manual review rate, including the blank observation | 111/111 — 100% | **93/111 — 83.8%** |
| Validation pass among nonempty primary candidates | Undefined | 46/86 — 53.5% |
| False extraction on the one absent field | 0/1 | 0/1 |

Two intentionally rejected captures account for 22 present strings. Restricted
to the ten template-matched captures, exact match is **77/88 — 87.5%**. This
subset is reported alongside, not instead of, the all-capture result.

Zero observed false acceptance in 18 accepted outputs is weak evidence, not a
production safety guarantee. The descriptive Wilson upper bound is about 17.6%;
even that is not a representative population bound for dependent synthetic data.
Precision for never-accepted fields is undefined, not 100%.

## All fifteen fields

Exact match below requires both correct canonical text and confirmed field
assignment. Counts include the deliberate quality/unsupported-template rejections.

| Information field | Exact / present | Assigned nonempty / present | Accepted correct / accepted | Result / limitation |
|---|---:|---:|---:|---|
| owner_name | 3/3 — 100% | 3/3 | — / 0 | All Latin test names read; review required. No Persian owner-name accuracy measured. |
| national_id | 3/3 — 100% | 3/3 | — / 0 | Valid and invalid test strings transcribed; checksum rejects the deliberately invalid one. Valid checksums remain unverified. |
| vin | 2/3 — 66.7% | 3/3 | — / 0 | Invalid-case `I` read as lowercase `l`, then canonical `L`; wrong but structurally valid. Review prevented acceptance. |
| plate | 0/3 — 0% | 3/3 | — / 0 | Leading Persian digit omitted; digit/letter spacing merged. Grammar rejects all three. |
| usage | 7/9 — 77.8% | 7/9 | 7/7 | English and Persian values correct on matched captures; synthetic-only acceptance. |
| system | 7/9 — 77.8% | 7/9 | — / 0 | Text correct on matched captures, but mixed-script type mismatch incorrectly invalidates the correct system too. |
| type | 6/9 — 66.7% | 7/9 | — / 0 | Mixed RTL/LTR serialization plus directional mark differs from canonical vocabulary. |
| model_year | 6/9 — 66.7% | 7/9 | — / 0 | Persian `1400` misread as `1390`; plausible range cannot detect the wrong year. |
| capacity | 6/9 — 66.7% | 7/9 | — / 0 | Arabic-Indic `٥` read as `fe)`; capacity units/domain rules remain unconfirmed. |
| fuel_type | 6/9 — 66.7% | 6/9 | 6/6 | Persian primary OCR empty; secondary correct, but intentionally not promoted. |
| color | 5/9 — 55.6% | 5/9 | 5/5 | Persian OCR incomplete; deliberately wrong label safely blocks one otherwise correct value. |
| engine_number | 6/9 — 66.7% | 7/9 | — / 0 | Ambiguous O/0/I/1 test misread; no repair attempted. Manufacturer rule unavailable. |
| chassis_number | 7/9 — 77.8% | 7/9 | — / 0 | Correct on matched captures; domain rule unavailable; not equated with VIN. |
| body_number | 7/9 — 77.8% | 7/9 | — / 0 | Correct on matched captures; domain rule unavailable. |
| serial_number | 6/8 — 75.0% | 6/8 | — / 0 | Correct on matched nonblank captures; one blank correctly remains unavailable. |

Every expected, extracted and accepted value for every capture is in the JSON
report's `after.rows`; native evidence is in `snapshots`. No incorrect or invalid
candidate was exposed as an accepted field in this evaluation.

## Root-cause accounting

**All 33 misses = 22 safe detection abstentions + 10 recognition/serialization
misses + 1 safe assignment abstention.** The following groups cover every miss;
the JSON failure ledger expands them to individual field observations.

| Capture / fields | Count | Root cause and downstream behavior |
|---|---:|---|
| `back-low-quality`, all eleven fields | 11 | Blur/contrast degradation prevents synthetic fiducial alignment. No template/ROI assignment, hence no accepted fields. Safe abstention; not a transcription error. Current outward reason is coarse (`no_supported_template`), not actionable quality diagnosis. |
| `back-unsupported`, all eleven fields | 11 | Deliberately changed identification header fails the registered template anchor. Correct unsupported-template rejection. |
| `back-mixed`, type | 1 | OCR returns `A آزمایشی` plus U+200E instead of logical `آزمایشی A`. This is a reading-order/control representation mismatch, not necessarily wrong visible letters. Normalization preserves the control and does not resolve equivalent bidi ordering; vocabulary and compatibility checks fail. |
| `back-mixed`, model_year | 1 | Raw OCR is `۱۳۹۰`, not reference `۱۴۰۰`; canonical `1390` is faithful normalization. The demo range admits both years, so validation cannot prove the transcription correct. Strategy disagreement and policy require review. |
| `back-mixed`, capacity | 1 | Raw `fe)` / `fo)` instead of Arabic-Indic `٥`: digit recognition/profile failure. No digit reached normalization. Units/meaning validation remains indeterminate. |
| `back-mixed`, fuel_type | 1 | PSM 7 returns empty; PSM 13 correctly returns `بنزین`. Conservative primary-only selection keeps the alternate as evidence but leaves the summary empty; review is correct. The `missing` summary must not be interpreted as physical absence. |
| `back-mixed`, color | 1 | Empty primary; secondary reads only `ی` instead of `سفید`. Recognition omission, with correct label/region evidence. No acceptance. |
| All three front captures, plate | 3 | Raw `۲ب ۳۴۵ ۶۷` omits leading `۱` and merges tokens. Canonical `2ب 345 67` reflects the OCR; grammar correctly fails. Secondary OCR is also wrong. |
| `back-ambiguous`, engine_number | 1 | `EN0O1I5S` → primary `ENO0O115S`; alternate `ENOONSS`. Glyph confusion/insertion. No identifier repair or acceptance; unavailable manufacturer rules remain explicit. |
| `front-invalid`, VIN | 1 | Printed forbidden `I` → OCR lowercase `l` → documented uppercase `L`. Syntax then passes despite wrong transcription. Structural validation is not truth; review blocks acceptance. |
| `back-swapped-label`, color | 1 | Value `WHITE` is correct, but observed label is `WRONG`, not `COLOR`. Correct assignment abstention; not a recognition or normalization failure. |

### Separating error layers

- **Geometry/assignment:** source ROI corner error against annotations is at most
  0.328 pixels for normal/rotated backs, 0.227 for fronts, 1.507 under perspective.
  There is no evidence of selecting neighboring fields in the transcription
  failures. The wrong-label gate is deliberate and correctly abstains.
- **Recognition:** the ten listed mismatches/omissions/serialization issues are
  visible in native raw OCR, before normalization.
- **Normalization:** no observed decimal-digit mapping or ASCII-casing
  implementation error. Mixed bidi equivalence remains an unresolved canonical
  representation gap; ambiguous identifier glyphs were not silently corrected.
- **Validation limits:** a wrong plausible year and wrong structurally valid VIN
  pass their narrow checks. That is not authoritative verification. The invalid
  national-ID checksum is detected, and malformed plates are rejected.
- **Validation-status defect:** the correct mixed-script `system` text is marked
  invalid because the type compatibility failure is applied to both fields.
  This should be a relationship-level review finding, not evidence that both
  transcriptions are invalid. It does not change text exact-match counts.
- **Selection/policy limits:** the correct secondary fuel candidate is not
  promoted; high-impact fields and incomplete domain rules always need review.
  Two strategies from the same model are not independent calibrated evidence.

Attribution is supported by raw text, label/transform evidence and rule outcomes.
A separate model/font ablation was not performed, so a specific font-versus-model
explanation for individual glyph confusion is not claimed.

## Tests and reproduction

There were **three** OCR tests among the four previous skips; the fourth was
POSIX permissions. All three OCR tests now pass, including the rendered dataset
test and the JSON/multipart HTTP tests. Final full suite:
**58 tests in 48.931 seconds: 57 passed, 0 failed, 1 POSIX-only skip.**
Passing integration tests assert clean-back extraction and conservative acceptance;
they do not assert that every challenging fixture is perfectly transcribed.

```powershell
$env:TESSERACT_CMD = "C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
$env:RUN_REAL_OCR = "1"
& $env:TESSERACT_CMD --version
& $env:TESSERACT_CMD --list-langs
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v

.\.venv312\Scripts\python.exe -B -m vehicle_ocr.evaluation `
  --dataset tests/fixtures/synthetic/rendered/annotations.json `
  --templates vehicle_ocr/templates/synthetic-v1.json `
  --output-dir "$env:LOCALAPPDATA\CarOCR-synthetic-evaluation-new"
```

The saved report used the same `evaluate_dataset` implementation directly with
`Tesseract()` and the frozen stored images, and additionally records input hashes.
Use a fresh private output directory; existing evaluation reports are not overwritten.

## Remaining gates

Next improvements should address Persian digit/single-word profiles, explicit bidi
canonicalization rules, alternative-candidate availability semantics, and
relationship-level validation status. These require their own regression tests
and evaluation; none were silently changed to raise this score.

Official card layouts, diverse approved real samples/ground truth, manufacturer
references, confidence calibration and production/security gates remain absent.
Real-card accuracy and production readiness remain **unverified**.
