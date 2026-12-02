# Field recognition optimization and reliability hardening

## Frozen baseline and evaluation protocol

The measured baseline is commit
`37f2bf908acd84515cd8481cb856482e37f215bb`, pipeline `local-slice/2`.
The original twelve PNGs, source/resolved annotations, v1 registry and published
actual-OCR reports are **unchanged**. Their hashes and original configuration
are recorded in `recognition-v2-baseline-freeze.json` and checked by regression tests.

Additional data was created **before optimization**:

- Development: eight captures, four synthetic groups.
- Holdout: twenty captures, four different synthetic groups.
- Both have explicit visible/canonical field annotations, new identifiers and
  independent group IDs. All perturbations stay with their base group.
- `tests/fixtures/recognition_v2/freeze.json` hashes every manifest/image.
- The holdout was not run or inspected during profile selection. Implementation,
  configuration and benchmark code were frozen in
  `recognition-v2-implementation-freeze.json` before its first OCR execution.

This holdout shares the renderer, Arial font, known vocabularies and synthetic
layouts with development. It reduces value/capture overfitting; it is **not**
evidence of real-card generalization, calibrated confidence or production readiness.

Actual OCR uses only the authorized local Tesseract executable through
`TESSERACT_CMD`. No mock recognizer is used in measurements. Baseline comparison
extracts the pinned committed Python modules into a temporary project directory,
runs them in a separate interpreter, and cleans up only that temporary directory.
It does not checkout/reset/revert the user's working tree. New and baseline runs
use the same frozen images, engine/model files and metric implementation.

## Executable changes

- **Independent field validation:** system/type compatibility is now recorded as
  a relationship conflict in `documentChecks` and `crossFieldConflicts`. It no
  longer overwrites either field's independent validation status.
- **Nonempty candidate selection:** a valid, unique unrestricted alternative can
  supply the summary when primary recognition is empty or invalid. Even invalid
  nonempty evidence is exposed as an invalid candidate rather than hidden as a
  physically missing field. `primaryRawText`, ordered `candidates`, selected ID
  and selection reason remain available. Alternative selection requires review.
- **Explicit bidi normalization:** `safe-canonical/2` implements the template
  opt-in `rtl_phrase_latin_suffix` policy for system/type. It canonicalizes script
  run order and removes LRM/RLM presentation marks, preserving raw OCR and logging
  operations. It does not reorder owner names/identifiers, remove bidi overrides,
  infer letters or spell-correct strings.
- **License plate components:** observed ink projections locate four component
  groups and individual digit runs. Persian letters and digits use dedicated
  language/PSM profiles. Component/glyph boxes, transforms and native OCR are
  retained. RTL versus LTR component order is resolved from the observed letter
  group, not expected fixture values. Assembly requires every expected component
  and digit count; absent/ambiguous glyphs are never manufactured.
- **Numeric recognition:** observed per-glyph digit candidates supplement
  whole-field OCR for year/national ID and explicitly configured synthetic capacity.
  Complete existing ASCII numeric readings are not replaced solely because a
  segmented candidate differs. Conflicting plausible alternatives remain visible
  and cannot become accepted critical values.
- **Identifier strategies:** original unrestricted Latin OCR is retained alongside
  scaled/contrast-normalized alternatives. Whitelist-only “repairs” cannot replace
  a nonempty invalid primary. Structural validity is never proof of correct OCR.
- **Vocabulary recognition:** additional content-tight word segmentation profiles
  improve short Persian words. Matching remains exact against unchanged versioned
  synthetic dictionaries; no fuzzy snapping, invented aliases or official
  vocabulary claims were introduced.
- **Alignment:** chromatic-direction fiducials tolerate contrast changes while
  retaining minimum chroma, compactness and quadrilateral checks. Contrast
  enhancement aids full-image identification and dedicated anchor OCR. Final
  template identifiers must still match **exactly**; no closest-layout fallback.

Pipeline is `local-slice/3`, extraction `roi-extraction/2`, selection
`evidence-selection/2`, policy `conservative-review/2`.
`synthetic-v2.json` versions recognition configuration for the **unchanged** printed
synthetic layouts; it is not an official card generation.

Critical and all real-template fields still cannot auto-accept. The eligible
synthetic auto-accept set remains only usage/fuel/color, with agreement, label,
quality and validation gates. More recognition coverage is not claimed to be
more accepted business-value coverage.

## Development evidence

Profile probes are saved separately:

- `recognition-v2-development-profiles.json`
- `recognition-v2-development-components.json`
- `recognition-v2-development-word-profiles.json`
- `recognition-v2-development-iteration1.json` and `iteration2.json`

Iteration 1 exposed front-perspective anchor failures and an incorrect segmented
plate candidate despite a correct whole-field alternative. Exact dedicated-anchor
OCR and safer candidate precedence addressed those issues. Persian word-mode
profiles recovered words without altering dictionary entries. Some glyphs still
remain ambiguous; no source values were edited to eliminate failures.

The first actual integration regression run exposed reduced English color
agreement with a Persian-only supplemental profile. A bilingual word profile
fixed that development regression. It was not bypassed by relaxing acceptance.

Final pre-holdout suite: **66 tests, 65 passed, 0 failed, 1 POSIX-only skip**,
78.132 seconds, with all actual-OCR integrations enabled.

## Reproduce

```powershell
$env:TESSERACT_CMD = "C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
$env:RUN_REAL_OCR = "1"
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v

# Substitute regression/development/holdout manifest paths as appropriate.
.\.venv312\Scripts\python.exe -B -m tests.recognition_benchmark `
  --dataset tests/fixtures/recognition_v2/holdout/annotations.json `
  --output docs/quality/holdout-new-run.json

# Same data, pinned historical implementation (no checkout/reset).
.\.venv312\Scripts\python.exe -B -m tests.recognition_benchmark `
  --dataset tests/fixtures/recognition_v2/holdout/annotations.json `
  --baseline-commit 37f2bf908acd84515cd8481cb856482e37f215bb `
  --output docs/quality/holdout-baseline-new-run.json
```

Outputs must be new paths: evaluation artifacts are never overwritten.
Source hashes in the implementation freeze distinguish measured code from later
changes. No software installation or external processing is required.

## Metric definitions

Reports contain all-case and template-matched exact match, CER, assignment-confirmed
extraction coverage, accepted precision/coverage, false acceptance and manual
review rate. Rejected captures remain in overall field denominators. Blank
ground-truth fields are evaluated separately; unsubmitted opposite sides are not
scored. Zero accepted values yields undefined precision/FAR, not 0%.

Template rejection accuracy is correct abstention on explicitly unsupported
captures; supported-template match rate is separately reported, including degraded
captures. Do not improve headline recall by silently excluding safe abstentions.

Runtime per document includes canonicalization, diagnostic/template/ROI OCR and
validation, but excludes initial adapter/model-hash setup, dataset scoring, API
transport and persistence. Runs are sequential with the same local Tesseract/model
configuration; every individual elapsed time is retained.

## Measured results after implementation freeze

All six runs completed using actual local Tesseract v5.4.0.20240606 and the same
fas/eng models. Reports are `recognition-v2-{regression,development,holdout}-
{baseline,optimized}.json`; `recognition-v2-comparison.json` joins metrics,
per-field results and every remaining miss. No code/profile tuning followed
inspection of holdout outputs.

| Metric | Original 12: baseline → v2 | New development 8: baseline → v2 | Held out 20: baseline → v2 |
|---|---|---|---|
| Overall field exact match | 77/110 (70.0%) → **80/110 (72.7%)** | 48/60 (80.0%) → **57/60 (95.0%)** | 66/150 (44.0%) → **80/150 (53.3%)** |
| CER, including abstentions | 21.9% → 20.0% | 11.9% → 2.9% | 46.8% → 40.9% |
| Assigned nonempty extraction coverage | 77.3% → 79.1% | 93.3% → 100% | 55.3% → 61.3% |
| Candidate text coverage, ignoring label gate | 78.2% → 90.0% | 93.3% → 100% | 55.3% → 80.0% |
| Accepted-field precision | 18/18 → 18/18 (100% observed) | 8/8 → 8/8 (100%) | 12/12 → 12/12 (100%) |
| Acceptance coverage | 16.4% → 16.4% | 13.3% → 13.3% | 8.0% → 8.0% |
| False acceptance | 0/18 → 0/18 observed | 0/8 → 0/8 | 0/12 → 0/12 |
| Manual review | 83.8% → 83.8% | 86.7% → 86.7% | 92.0% → 92.0% |
| Unsupported-template rejection | 1/1 → 1/1 | No negative cases | 4/4 → 4/4 |
| Supported template match coverage | 10/11 → 11/11 | 8/8 → 8/8 | 12/16 → 16/16 |
| Mean document runtime | 2.17s → 3.85s | 2.27s → 3.72s | 1.72s → 3.31s |
| P95 document runtime | 2.97s → 4.73s | 3.03s → 4.60s | 3.86s → 4.87s |

### Template-matched accuracy needs its denominator

Matched-only accuracy is 87.5% → **80.8%** on the original set and
73.3% → **66.7%** on holdout. This conditional drop is not hidden: the new matcher
admits degraded captures that were previously rejected, and many labels there
remain unreadable. On the *same captures matched by both versions*, v2 exact
match is **80/88 (90.9%)** versus baseline 77/88 on regression, and **80/90 (88.9%)**
versus baseline 66/90 on holdout. Both the changing-coverage and common-capture
comparisons are provided; neither substitutes for the overall numbers.

Runtime increases partly because more captures reach ROI recognition, and partly
because of added anchor/glyph/alternative calls. The workload is still sequential.
Automatic acceptance did **not** improve; critical policy was not relaxed.

## All fifteen fields: exact / present observations

Counts include unsupported/poor captures. Opposite-side unsubmitted fields are
excluded. The one absent original serial field is excluded from present-string
exact match and retained in absence metrics.

| Field | Original baseline → v2 | Development baseline → v2 | Holdout baseline → v2 |
|---|---:|---:|---:|
| owner_name | 3/3 → 3/3 | 4/4 → 4/4 | 6/10 → 6/10 |
| national_id | 3/3 → 3/3 | 2/4 → 2/4 | 3/10 → 5/10 |
| vin | 2/3 → 2/3 | 4/4 → 4/4 | 6/10 → 6/10 |
| plate | **0/3 → 0/3** | 0/4 → 4/4 | 0/10 → 3/10 |
| usage | 7/9 → 7/9 | 4/4 → 4/4 | 6/10 → 6/10 |
| system | 7/9 → 7/9 | 4/4 → 4/4 | 6/10 → 6/10 |
| type | 6/9 → 7/9 | 2/4 → 4/4 | 3/10 → 6/10 |
| model_year | 6/9 → 6/9 | 4/4 → 4/4 | 3/10 → 4/10 |
| capacity | **6/9 → 6/9** | 4/4 → 4/4 | **3/10 → 3/10** |
| fuel_type | 6/9 → 7/9 | 2/4 → 4/4 | 3/10 → 6/10 |
| color | 5/9 → 6/9 | 2/4 → 3/4 | 3/10 → 5/10 |
| engine_number | 6/9 → 6/9 | 4/4 → 4/4 | 6/10 → 6/10 |
| chassis_number | 7/9 → 7/9 | 4/4 → 4/4 | 6/10 → 6/10 |
| body_number | 7/9 → 7/9 | 4/4 → 4/4 | 6/10 → 6/10 |
| serial_number | 6/8 → 6/8 | 4/4 → 4/4 | 6/10 → 6/10 |

This is a partial optimization, not a solved plate/numeric problem. Plate results
generalize poorly from development and remain **0/3 on the original cards**.
Capacity and identifier exact-match results did not improve on several sets.
Those failures remain visible; no ground truth or thresholds were changed to
make them disappear.

## Confirmed defects and remaining failures

### Fixed, with regression evidence

- Correct system text no longer becomes invalid solely because type conflicts.
  Independent field checks remain intact; relationship failures are separately
  reviewable. The deliberately conflicting-system/type unit test checks both
  field validators remain passing while the relationship fails.
- Empty primary plus valid secondary is no longer hidden as absence:
  the selected candidate, primary raw value, all alternatives and selection reason
  remain explicit. Alternative selection still requires review.
- The original mixed-script type now canonicalizes deterministically to the
  configured representation, so its independent dictionary/compatibility checks
  pass rather than incorrectly rejecting equivalent run order.
- Missing plate parts and failed digit observations cannot be reconstructed;
  tests exercise both without any OCR guessing fallback.

### Remaining: every miss retained in the comparison artifact

Original set: **30 misses = 11 safe unsupported-template abstentions + 12 label
assignment abstentions + 7 assigned-field transcription failures**.
Holdout: **70 misses = 30 safe unsupported-template abstentions + 28 label-gate
abstentions + 12 assigned-field transcription failures**.
Development has three remaining transcription failures.

The label-gate category includes cases with additional wrong text; it is a
primary attribution, not proof recognition was otherwise correct. On holdout,
89 candidate texts match ground truth but only 80 have confirmed assignment.

- **Plate recognition:** component OCR recovers the leading `12` and letter `ب`
  on the original plate, but the `4` glyph yields multiple characters (`۳۴`) and
  the `6` glyph yields a non-digit. Complete assembly is therefore correctly
  refused, preserving the original invalid whole-plate candidate. Similar
  per-glyph failures explain mixed-script holdout plates. No missing digits are
  filled from the expected lengths. All plate/identifier candidates require review.
- **Numeric recognition:** segmented Persian `1400` can become `1300`, and held-out
  `1401` becomes `1301`; a plausible year still passes range checking. Arabic-Indic
  `٦` may be read as `4` or `9`. One perspective national ID remains a partial
  one-digit reading because component evidence is incomplete. Selection metadata
  explicitly exposes the differing plausible candidates; none is accepted.
- **Identifier ambiguity:** original VIN `I/l/L` and engine `O/0/I/1` confusion
  persists. Structural validity is only a finding, not recognition proof. Original
  unrestricted readings and conflicting alternatives are retained rather than
  repaired from format expectations.
- **Vocabulary recognition:** a perspective Persian color still reads `ua`;
  it remains invalid, not snapped to the known color. Unknown/ambiguous dictionary
  observations cannot become accepted values.
- **Assignment/quality:** faint fiducials and headers can now align, but many
  degraded printed field labels still fail exact label checks. Value candidates
  may be useful for human review, but are not accepted/assigned by location alone.
  This is why improved template coverage did not produce similar usable-field
  coverage or lower manual review.
- **Normalization/validation:** bidi representation and cross-field propagation
  defects are fixed. No observed safe digit-mapping error was introduced; wrong
  digit observations remain recognition errors. Plausibility/checksum/grammar
  cannot verify vehicle identity or replace calibration/authoritative data.

## Remaining gates

Zero observed false acceptance in a tiny accepted subset is not a calibrated
safety guarantee. The holdout shares the font/layout/vocabulary and tests only
the synthetic civilian plate form (including letter `ب`), not all Iranian plate
classes or diverse Persian owner names. There are no approved real-card examples,
official domain dictionaries/manufacturer rules or representative calibration data.

Real-card template recognition/accuracy, confidence calibration, and production
readiness remain **unverified**. Further optimization needs another untouched
evaluation set or an explicitly declared reused holdout; this one was not retuned.
