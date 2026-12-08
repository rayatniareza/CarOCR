# Task 002 implementation backlog

| Milestone | Work and dependencies | Acceptance |
|---|---|---|
| M1 | Versioned synthetic local benchmark; no new real-image collection | Report versions, denominators and fixture results, not real-card accuracy |
| M2 | Isolated JPEG/PNG decode and conservative preprocessing | Reject invalid input; trace orientation and quality; abstain on unknown geometry |
| M3 | Local replaceable OCR and conservative extraction; follows M2 | Preserve machine evidence, independent VIN/chassis, nullable calibration and unavailable states |
| M4 | Authenticated upload, immutable results and append-only review; follows M2–M3 | End-to-end upload to stored OCR; reject unauthorized and stale edits |
| M5 | Local operations, reliability and release gates | Test deletion and security controls; require representative benchmark and security sign-off before production |

First slice spans M2–M4. No starter images are present; use generated fixtures.

## Resume checkpoint

- The project directory is writable at the OS level, but OpenCode still returned `Permission denied: edit` for `vehicle_ocr/__init__.py` and did not create it. `.opencode/agents/ocr-lead.md` denies edits by default and only allows `docs/**` and `tasks/**`. Application files were not written through another tool.
- The baseline explicitly requires authorization for every object/action and an authenticated review actor (sections 4 and 6). The first slice should use the smallest access control that meets those requirements, not add an account-management or external identity service.
- The local virtual environment has Pillow 12.3.0. Tesseract is not on `PATH`; the earlier Homebrew output identifies 5.5.5 as the candidate formula but does not establish a working installation or available language packs.
- No application or tests ran. Next: enable source and test edits in the active agent, verify the actual Tesseract version and `fas`/`eng` availability, then implement and run the synthetic end-to-end slice.

## Swagger verification — first execution

- `pwd` confirmed the project directory and shell execution works. The active
  agent specifies `shell: ask`; no separate approval prompt was visible to the
  assistant during read-only checks.
- `.venv` imports Pillow 12.3.0. Tesseract was not found on `PATH` or at common
  package-manager paths, so `fas` and `eng` could not be verified. The local
  `swagger-ui-dist` dependency was absent. No installation attempted pending
  approval.
- `.venv/bin/python -B -m unittest discover -s tests -v`: 9 tests in 8.652 s;
  7 passed, 2 opt-in tests skipped. Passing tests exercised loopback HTTP with
  stub recognition, synthetic PNG/JPEG uploads, auth, schema and docs routes
  with asset fixtures, field/status shape, SQLite retrieval and deletion.
- The real OCR tests, installed Swagger UI and live port 8765 remain pending.

## Validated Field Extraction — 2026-12-01

This checkpoint supersedes the older implementation/environment statements
above; those are retained as history. The user explicitly authorized executable
implementation using synthetic fixtures, local processing only, and the limited
resource/executable checks recorded below. No real images were searched for,
read, copied, uploaded or inferred.

### Implemented functionality

- `vehicle_ocr/templates.py`, `templates/synthetic-v1.json`: configurable,
  versioned registry with normalized field/label regions, actual-side and
  template/version identification, source/approval metadata, config bounds and
  registry digest. No layouts are assumed by default. Synthetic layouts are
  explicitly separate from real-card registration.
- `geometry.py`: four-landmark homographies, rotation/perspective rectification,
  inverse/source polygons, cardinal rotation probes for text anchors, and
  ambiguous/unsafe geometry rejection. Synthetic color fiducials are test-only;
  real registry extensions use approved unique printed text anchors, not assumed
  colored official-card markers. This is not a general learned card detector.
- `extraction.py`, `ocr.py`: per-field cropped recognition, original versus
  grayscale/upscaled/autocontrasted strategies, language/PSM/identifier settings,
  optional whitelists, preserved unfiltered primary/alternative candidates,
  TSV/token/raw-score provenance, label-to-field checks and a bounded extraction
  deadline. Whitelisted alternatives never silently replace the primary.
- `normalization.py`: independent `safe-canonical/1`, Persian/Arabic digits,
  NFKC, whitespace, letter/punctuation forms, ASCII identifier casing and optional
  versioned exact vocabulary mappings. Ambiguous characters/internal identifier
  spacing are preserved and flagged, not repaired.
- `validation.py`: personal ten-digit ID mod-11 under an explicit identifier-kind
  rule; VIN structure and optional jurisdiction-specific check digit; synthetic
  civilian plate grammar/components; configured year/calendar ranges, vocabularies,
  system/type compatibility and sourced fixed-width manufacturer-pattern support.
  Real manufacturer rules/vocabularies were not supplied. Capacity semantics and
  unsupported domain rules remain indeterminate. No authoritative verification.
- `pipeline.py`: all fifteen stable field keys, source-side/box evidence,
  candidate versus accepted values, explicit invalid/missing/not-submitted/
  uncertain/review states, document checks and repeated-field consistency without
  overwriting either observation. Conflicting observations lose acceptance.
  VIN/chassis equivalence is not assumed.
- Acceptance is deliberately narrow: only synthetic `usage`, `fuel_type`, `color`
  can auto-accept with confirmed labels, strategy agreement, complete passing rules
  and no warnings. High-impact identifiers and **all real-template candidates**
  require review. No raw Tesseract score is treated as calibrated confidence.
- `api.py`, `swagger.py`: both existing upload transports execute extraction;
  additive `vehicle-card/1` fields with `local-slice/2`, updated OpenAPI and
  `--templates` / `--tesseract`. Executable resolution is explicit argument,
  `TESSERACT_CMD`, legacy `TESSERACT_EXECUTABLE`, then PATH. Existing persisted
  snapshots and GET/DELETE are unchanged; no migrations or new dependencies.
- `rendering.py`, `synthetic.py`: twelve rendered PNG fixtures and explicit
  independent annotations, mixed scripts/digits, challenging captures and grouped
  perturbations. Arial glyphs verified. Pillow RAQM is unavailable; Windows GDI
  complex-script rendering is used instead. Joined Persian measured 56 pixels
  versus 104 pixels with separated letters; shaping tests passed.
- `evaluation.py`: runnable local before/after evaluation, expected versus
  candidate/accepted values per field, field exact match/CER, assignment-confirmed
  coverage, candidate/accepted coverage, validation pass, false acceptance,
  absent/unscorable and review rates, counts/descriptive intervals and subgroup
  reports. No accepted outputs => undefined false-acceptance (`null`), not 0%.
  Synthetic perturbations share group IDs and are development data, not a held-out
  real-card benchmark.

### Actual verification

Final command, PowerShell from the repository root:

```powershell
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
```

**58 tests in 15.210 seconds: 54 passed, 0 failed, 4 skipped.**

Skipped:

1. Actual rendered-dataset Tesseract extraction integration:
   **NOT EXECUTED — ENVIRONMENT BLOCKED**.
2. Existing real-Tesseract JSON HTTP integration: not executed.
3. Existing real-Tesseract multipart/installed-Swagger integration: not executed.
4. POSIX permissions test: not applicable on Windows.

Passing tests cover all fifteen field mappings with an explicitly named
`annotation-double`, real synthetic image decoding/cropping/rectification,
Persian shaping, normalization, checksum/grammar/vocabulary checks, valid-looking
wrong identifiers, alternate-candidate disagreement, missing fields, wrong labels,
poor quality, rotation/perspective, unsupported/ambiguous templates, cross-side
conflict, compatibility failures, ROI timeout versus missing semantics,
JSON/multipart persistence and the existing authentication/security regressions.
**Mocked recognition contracts are not actual OCR measurements.**

Additional executed commands/results:

- `python -B -m vehicle_ocr.synthetic --font "C:\Windows\Fonts\arial.ttf" --output tests/fixtures/synthetic/rendered`
  using `.venv312\Scripts\python.exe`: rendered all twelve synthetic fixtures.
- Verified all twelve generated PNGs and parsed the resolved annotations and both
  JSON report/example artifacts successfully.
- `python -B -m vehicle_ocr.api --help` and
  `python -B -m vehicle_ocr.evaluation --help`: exit 0; new CLI options available.
- `git diff --check`: exit 0, with only README's LF/CRLF conversion warning.
- An initial targeted extraction-test run exposed a Windows default-encoding
  error in a test registry read; fixed with explicit UTF-8. Final suite above
  passes. No failed test is being presented as successful.

### Field and validation results: contract tests only

For `back-clean`, the eleven expected strings reached their stable field keys:

| Field | Annotated/candidate value in mocked contract | Decision |
|---|---|---|
| usage | PERSONAL | Accepted, synthetic transcription only |
| system | DEMO | Unverified; review |
| type | TYPE-A | Unverified; review |
| model_year | 1400 | Configured demo year check passes; review |
| capacity | 5 | Semantics/units indeterminate; review |
| fuel_type | PETROL | Accepted, synthetic transcription only |
| color | WHITE | Accepted, synthetic transcription only |
| engine_number | EN234679 | Manufacturer rule unavailable; review |
| chassis_number | CH234679 | Manufacturer rule unavailable; review |
| body_number | BD234679 | Manufacturer rule unavailable; review |
| serial_number | SR234679 | Manufacturer rule unavailable; review |

Front mapping and plate components also passed contract tests. Valid checksum/
VIN structure did not auto-accept national IDs or VINs. Wrong checksum/forbidden
VIN characters produced invalid results. Conflicting/ambiguous alternatives,
unknown labels, incomplete rules and unsupported layouts did not yield accepted
business values.

False acceptance, by test type:

- Policy/contract tests: structurally valid but wrong/unverified critical
  identifiers remained unaccepted. This is deterministic policy evidence only.
- Metrics unit test: deliberately injected one wrong accepted value and verified
  it was counted as 1/1 false acceptance; correctly/incorrectly unaccepted
  candidates are counted separately.
- Actual OCR false acceptance and all actual OCR accuracy/coverage/review metrics:
  **null — not executed**, not a measured zero.

### Limited executable discovery and blockers

User-authorized, nonrecursive discovery:

- `Get-Command tesseract -ErrorAction SilentlyContinue`: no command found.
- `where.exe tesseract`: exit 1, no executable found.
- `TESSERACT_CMD`: unset in process, user and machine scopes.
- `C:\Program Files\Tesseract-OCR\tesseract.exe`: absent.
- `C:\Program Files (x86)\Tesseract-OCR\tesseract.exe`: absent.
- Existing project-level executable configuration: no available configured
  executable found (`vehicle_ocr`, `.opencode`, `opencode.json`).
- `C:\Windows\Fonts\arial.ttf`: present; required glyph/shaping checks passed.

Therefore installed Tesseract version and `fas`/`eng` availability cannot be
verified here. No filesystem-wide/private-image search, software installation,
system PATH modification, external OCR service or production operation occurred.

Real Iranian template recognition, real-card field accuracy, confidence
calibration and production readiness remain explicitly blocked pending approved
samples/ground truth, domain references and evaluation/security gates. The review
event API and general natural-image card detector are not implemented. Synthetic
test success does not resolve any of these blockers.

### Deliverables and remaining commands

- `tests/fixtures/synthetic/annotations.json` and `rendered/`: source/resolved
  ground truth and twelve rendered test images.
- `docs/quality/synthetic-contract-example.json`: full before/after structured
  evidence example, explicitly **annotation-double, not actual OCR**.
- `docs/quality/synthetic-validation-report.json`: environment verification,
  per-field expected/actual placeholders and null actual-OCR metrics.
- `docs/quality/VALIDATED-FIELD-EXTRACTION.md`: contract semantics, real-template
  registration and approved-dataset evaluation instructions.

After supplying a real installed executable (no PATH change needed):

```powershell
$env:TESSERACT_CMD = Read-Host "Absolute path to installed tesseract.exe"
if (!(Test-Path -LiteralPath $env:TESSERACT_CMD -PathType Leaf)) { throw "Tesseract executable missing" }
& $env:TESSERACT_CMD --version
& $env:TESSERACT_CMD --list-langs
# Verify fas and eng; set OCR_TESSDATA if model discovery requires it.
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
$env:RUN_REAL_OCR = "1"
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
Remove-Item Env:RUN_REAL_OCR

.\.venv312\Scripts\python.exe -B -m vehicle_ocr.evaluation `
  --dataset tests/fixtures/synthetic/rendered/annotations.json `
  --templates vehicle_ocr/templates/synthetic-v1.json `
  --output-dir "$env:LOCALAPPDATA\CarOCR-synthetic-evaluation-new"
```

Use a new private output directory; the evaluator refuses to overwrite a report.
The evaluation produces actual expected/extracted/accepted rows and metrics only
when the local engine really executes. Unrelated pre-existing working-tree changes
were left untouched. No production-ready claim or deployment is authorized.

## Actual Tesseract measurement — executable blocker resolved

The user supplied and explicitly authorized:
`C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`.
This checkpoint supersedes the earlier missing-executable/null-metric checkpoint,
which remains historical. Real-card and production gates are **not** resolved.

### Environment and tests actually executed

- Set process-local `TESSERACT_CMD` to the authorized absolute path for each run.
  No system PATH or persistent configuration was changed.
- Verified the file exists, then executed it directly with `--version` and
  `--list-langs`: **Tesseract v5.4.0.20240606**, Leptonica 1.84.1;
  **eng, fas, osd** available. The adapter additionally hashed the fas/eng models.
- Final full-suite command:

```powershell
$env:TESSERACT_CMD = "C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
$env:RUN_REAL_OCR = "1"
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
```

**58 tests in 48.931 seconds: 57 passed, 0 failed, 1 skipped.**
The prior four skips contained **three actual-OCR integrations**, not four:
the full rendered-dataset extraction test, real JSON HTTP OCR, and real multipart
HTTP/installed-Swagger OCR all now passed. The one remaining skip is POSIX
permissions, inapplicable on Windows.

Passing integrations establish actual execution, clean-back extraction and
conservative acceptance; they do not mean every challenging transcription is exact.
The full suite also contains explicitly mocked contract/unit tests, but **no mock
recognizer was used in the actual dataset measurement below**.

### Measured before/after, all twelve stored synthetic fixtures

Ran `evaluate_dataset` with the actual `Tesseract()` adapter and all twelve
`tests/fixtures/synthetic/rendered/*.png` images referenced by the frozen manifest.
The before configuration uses an empty registry: raw OCR is available but there
is no structured assignment. After enables the synthetic registry. No OCR profile,
template, normalizer or acceptance-policy tuning was performed during evaluation.

| Metric | Before | Actual after |
|---|---:|---:|
| Assignment-confirmed field exact match | 0/110 | **77/110 = 70.0%** |
| Candidate text exact match | 0/110 | 78/110 = 70.9% |
| CER, including abstentions as empty text | 749/749 = 100% | 164/749 = 21.9% |
| Extraction coverage (assigned, nonempty) | 0/110 | **85/110 = 77.3%** |
| Accepted coverage | 0/110 | 18/110 = 16.4% |
| Accepted-field precision | null; no accepted values | **18/18 = 100% observed** |
| False acceptance | null; no accepted values | **0/18 = 0% observed** |
| Manual review | 111/111 = 100% | **93/111 = 83.8%** |
| Validation pass among nonempty primary candidates | null | 46/86 = 53.5% |
| False extraction on the one absent serial field | 0/1 | 0/1 |

Denominators: 111 annotated field observations, including 110 present strings
and one blank. Opposite-side `not_submitted` fields are excluded. Both intentionally
rejected captures stay in the headline numbers; they account for 22 strings.
Among ten template-matched captures, exact match is 77/88 = 87.5%.
The before number is a **structured extraction baseline**, not raw OCR accuracy.

Accepted fields were only usage (7/7 correct), fuel (6/6), color (5/5), all in the
synthetic-only scope. No owner/national/VIN/plate/engine/chassis/body/serial identifier
was auto-accepted. Precision for never-accepted fields is undefined. Zero errors
in 18 accepted outputs is not a safety guarantee: descriptive Wilson upper FAR
bound is approximately 17.6%, and these dependent synthetic observations are
not representative population evidence.

### All fifteen fields: exact / present, actual OCR

| Field | Exact / present | Assigned nonempty | Accepted correct / accepted |
|---|---:|---:|---:|
| owner_name | 3/3 | 3 | — / 0 |
| national_id | 3/3 | 3 | — / 0 |
| vin | 2/3 | 3 | — / 0 |
| plate | 0/3 | 3 | — / 0 |
| usage | 7/9 | 7 | 7/7 |
| system | 7/9 | 7 | — / 0 |
| type | 6/9 | 7 | — / 0 |
| model_year | 6/9 | 7 | — / 0 |
| capacity | 6/9 | 7 | — / 0 |
| fuel_type | 6/9 | 6 | 6/6 |
| color | 5/9 | 5 | 5/5 |
| engine_number | 6/9 | 7 | — / 0 |
| chassis_number | 7/9 | 7 | — / 0 |
| body_number | 7/9 | 7 | — / 0 |
| serial_number | 6/8 | 6 | — / 0 |

### Error attribution: every miss accounted for

All **33 exact-extraction misses**:

- **11 quality/alignment abstentions:** degraded synthetic fiducials prevent a
  template match; no ROI extraction attempted. The coarse outward reason does
  not yet distinguish recapture guidance from unsupported-layout rejection.
- **11 unsupported-template abstentions:** deliberately changed identification
  header fails the registry anchor. Correct safety behavior.
- **10 recognition/serialization misses:** mixed-script type reading order with
  U+200E (1), Persian year 1400 → 1390 (1), Arabic-Indic five → `fe)` (1),
  primary fuel/color omissions (2), leading plate digit/spacing omission across
  all front captures (3), ambiguous engine glyphs (1), forbidden VIN `I` read
  as lowercase `l` (1).
- **1 assignment abstention:** `WHITE` is read correctly, but deliberately wrong
  label `WRONG` does not match `COLOR`. No accepted field.

The primary fuel ROI is empty although its secondary candidate correctly reads
`بنزین`; the conservative selection policy retains it as evidence without
promoting it. Thus candidate selection, not absence of all recognition evidence,
also limits coverage.

No decimal-digit mapping or ASCII-casing implementation error was observed.
Type has an unresolved mixed-direction canonical representation gap. VIN `l` → `L`
is the documented casing transformation after the OCR glyph error, not a repair
of a recognized `I`. Ground-truth ROI comparison gives maximum corner errors of
0.328 px for normal/rotated backs, 0.227 px for fronts, 1.507 px for perspective;
there is no evidence of neighboring-field cropping in these failures.

Validation findings:

- The deliberately invalid national-ID checksum is caught.
- All three malformed recognized plates fail the configured grammar.
- Wrong but plausible year `1390` and wrong structurally valid VIN ending `L`
  pass their narrow checks. Review still blocks acceptance; syntax/range validity
  is not transcription correctness or authoritative verification.
- **Validation-status defect:** correct `system` text on `back-mixed` becomes
  invalid because the type compatibility failure is propagated to both fields.
  This should be a relationship-level review finding, not proof both texts are
  invalid. It is separate from the 33 text/assignment misses.
- Capacity semantics, manufacturer identifier patterns and official vocabularies
  remain unconfirmed; all authoritative verification is `not_run`.

No font/model ablation was performed, so glyph confusion is attributed to the
observed OCR/profile stage without claiming a proven font-versus-model cause.

### Saved evidence, code changes and reproduction

- `docs/quality/synthetic-actual-ocr-evaluation.json`: actual before/after metrics,
  all per-field expected/extracted/accepted rows, native OCR/transform/rule evidence,
  engine/model versions, registry digest and manifest/image hashes.
- `docs/quality/synthetic-actual-ocr-failures.json`: individually classified ledger
  of all 33 misses plus the validation-status side effect.
- `docs/quality/SYNTHETIC-ACTUAL-OCR-REPORT.md`: business-readable full report.
- `evaluation.py`: added explicit accepted-field precision metric;
  `tests/test_extraction.py`: corresponding zero/undefined-denominator assertions.
  Extraction/normalization/validation/acceptance behavior was not changed.
- Updated the implementation guide and marked the prior null-metric report
  historical rather than silently presenting it as current.

Repeat the test command above, or evaluate to a new private directory:

```powershell
.\.venv312\Scripts\python.exe -B -m vehicle_ocr.evaluation `
  --dataset tests/fixtures/synthetic/rendered/annotations.json `
  --templates vehicle_ocr/templates/synthetic-v1.json `
  --output-dir "$env:LOCALAPPDATA\CarOCR-synthetic-evaluation-new"
```

No private images, external processing, dependency installation or system
configuration changes were used. Official real-card recognition/accuracy,
confidence calibration and production readiness remain **unverified** until
approved representative real-card samples and ground truth are evaluated.

## Field Recognition Optimization & Reliability Hardening — 2026-12-02

### Baseline preservation and data separation

- Baseline implementation pinned to commit
  `37f2bf908acd84515cd8481cb856482e37f215bb`, pipeline `local-slice/2`.
- Original twelve rendered fixtures, all original ground truth, v1 template
  registry and prior measured reports preserved byte-for-byte. Hashes/configuration
  are in `docs/quality/recognition-v2-baseline-freeze.json`; regression tests verify
  them. No expected values were changed to match OCR.
- Created eight development captures/four groups and twenty held-out captures/
  four different groups before optimization. New identifiers are distinct from
  the original data. Group/manifest/image hashes are frozen under
  `tests/fixtures/recognition_v2/freeze.json`.
- Profile probes and two development iterations used development data. The
  holdout was not executed/inspected during tuning. Source/configuration was
  frozen in `recognition-v2-implementation-freeze.json` before the first holdout
  run. No source/profile tuning followed its results.
- This is a limited synthetic holdout sharing renderer, Arial font, layouts,
  vocabularies and plate-letter form; it is not real-card or broad font/layout
  generalization evidence.

### Executable work

- Fixed system/type validation propagation: independent validators are preserved;
  relationship failures live in document checks and `crossFieldConflicts`.
- Fixed empty-primary selection: expose supported nonempty alternatives, retain
  primary raw text and all candidate evidence, record selection ID/reason, and
  require review. Whitelist-only repairs cannot replace a nonempty invalid primary.
- Added template-scoped deterministic RTL-phrase/Latin-suffix canonicalization,
  logging LRM/RLM removal/run ordering while preserving source text. It does not
  reorder personal names/identifiers or erase bidi overrides.
- Added dedicated observed plate-component and numeric-glyph segmentation/OCR,
  with Persian-only character/word profiles, spatial boxes, transforms and native
  OCR provenance. Missing/ambiguous digit observations cannot be reconstructed
  from expected lengths or fixture values.
- Evaluated numeric, Latin and Persian word preprocessing/PSM/language variants.
  Original unrestricted readings remain available. No manufacturer/value repair,
  fuzzy dictionary snapping or authoritative-verification claim was added.
- Added content-tight scaled/contrast-normalized alternatives and exact
  versioned synthetic vocabulary matching.
- Improved degraded synthetic landmark detection through relative chroma and
  enhanced alignment/anchor recognition. Final identifiers still match exactly;
  unsupported-template fallback was not weakened.
- Added opt-in `vehicle_ocr/templates/synthetic-v2.json` for unchanged printed
  synthetic layouts, keeping v1 immutable.
- Versions: pipeline `local-slice/3`, extraction `roi-extraction/2`,
  normalization `safe-canonical/2`, selection `evidence-selection/2`,
  review policy `conservative-review/2`.
- The auto-accept set is unchanged: only synthetic usage/fuel/color. Critical
  identifiers and all real-template values remain review-only. Conflicting
  plausible numbers remain visible as candidates, never accepted corrections.

Changed executable files include `extraction.py`, `normalization.py`, `geometry.py`,
`ocr.py`, `pipeline.py`, `templates.py`, plus new `roi.py`, `segmentation.py`,
`components.py`, v2 registry and reproducible dataset/benchmark helpers.

### Tests actually executed

```powershell
$env:TESSERACT_CMD = "C:\Users\r.rayatnia\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
$env:SYNTHETIC_FONT = "C:\Windows\Fonts\arial.ttf"
$env:RUN_REAL_OCR = "1"
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
```

Final pre-holdout result: **66 tests in 78.132 seconds: 65 passed, 0 failed,
1 POSIX-only skip**. Actual Tesseract integrations were enabled and passed.

New/updated regressions cover independent validation versus relationship conflict,
empty-primary evidence selection, invalid alternatives, deterministic/idempotent
bidi policy and scope, plausible numeric disagreements, missing plate parts,
failed glyph observations, baseline immutability and disjoint frozen datasets.

An intermediate run failed the existing actual clean-color acceptance assertion:
a Persian-only supplemental profile weakened English agreement. Bilingual word
configuration fixed that regression; the assertion/acceptance policy was not
relaxed to conceal the failure. Development probes and intermediate results are
retained separately from final evaluation artifacts.

### Actual OCR benchmark results

Ran both implementations on original regression (12), development (8), and
held-out (20) fixtures: **80 document/version runs**, with actual local Tesseract
v5.4.0.20240606 and the same fas/eng models; no mocked recognition.

The pinned baseline is loaded into a temporary project-local directory and
executed in a separate interpreter. No checkout/reset or user-file rollback was
used. Each report retains per-document timing, OCR/model versions, registry and
dataset digest, snapshots, candidates, and per-field expected/observed values.

| Metric | Original baseline → optimized | Development baseline → optimized | Holdout baseline → optimized |
|---|---|---|---|
| Overall field exact match | **77/110 (70.0%) → 80/110 (72.7%)** | **48/60 (80.0%) → 57/60 (95.0%)** | **66/150 (44.0%) → 80/150 (53.3%)** |
| CER including abstentions | 21.9% → 20.0% | 11.9% → 2.9% | 46.8% → 40.9% |
| Assigned nonempty coverage | 77.3% → 79.1% | 93.3% → 100% | 55.3% → 61.3% |
| Accepted precision | 18/18 → 18/18 | 8/8 → 8/8 | 12/12 → 12/12 |
| Acceptance coverage | 16.4% → 16.4% | 13.3% → 13.3% | 8.0% → 8.0% |
| False acceptance | 0/18 → 0/18 observed | 0/8 → 0/8 | 0/12 → 0/12 |
| Manual review | 83.8% → 83.8% | 86.7% → 86.7% | 92.0% → 92.0% |
| Unsupported-template rejection | 1/1 → 1/1 | No negatives | 4/4 → 4/4 |
| Supported template matches | 10/11 → 11/11 | 8/8 → 8/8 | 12/16 → 16/16 |
| Mean document runtime | 2.17s → 3.85s | 2.27s → 3.72s | 1.72s → 3.31s |
| P95 runtime | 2.97s → 4.73s | 3.03s → 4.60s | 3.86s → 4.87s |

Conditional template-matched accuracy drops as harder captures are admitted:
original **87.5% → 80.8%**, holdout **73.3% → 66.7%**. On the *same captures
matched by both implementations*, optimized accuracy is **80/88 (90.9%)**
versus baseline 77/88 on original data, and **80/90 (88.9%)** versus baseline
66/90 on holdout. The report includes all three views rather than excluding
newly matched difficult cases.

Accepted precision is observed on a tiny synthetic usage/fuel/color subset,
not a calibrated safety guarantee. No critical-field automatic coverage was
introduced. Runtime includes image/diagnostic/template/ROI processing and validation,
but excludes adapter setup/hash initialization, scoring, API/persistence latency.

### Per-field before/after: exact / present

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

### Failure analysis and honest limitations

- Original: **30 misses = 11 safe unsupported-template abstentions + 12 label-gate
  abstentions + 7 assigned-field transcription failures**.
- Holdout: **70 misses = 30 safe unsupported-template abstentions + 28 label-gate
  abstentions + 12 assigned-field transcription failures**. Label-gate failures
  may additionally have wrong text; this is primary attribution, not proof their
  recognition was correct.
- Dedicated plate code improves development and some holdout values but remains
  **0/3 on original plates**. Native component evidence recovers leading `12`/letter,
  but `4` can yield multi-character `۳۴`, and `6` can yield a non-digit. Incomplete
  assembly is refused rather than repaired. This plate problem is not solved.
- Year `1400` can become observed `1300`, held-out `1401` can become `1301`, and
  Arabic-Indic capacity `٦` can become `4`/`9`. Plausible incorrect candidates
  remain review-only. Some national-ID component evidence is incomplete.
- Original VIN and engine ambiguous-character errors remain. Evaluated alternatives
  are retained, not used to invent manufacturer-correct identifiers.
- One perspective color remains `ua`, explicitly invalid rather than dictionary-
  snapped to the known color.
- Improved degraded alignment does not make unreadable field labels trustworthy.
  Nine held-out candidate texts are correct but still lack confirmed assignment.
  Value/candidate coverage improves more than usable assigned-field coverage.
- Bidi/cross-field propagation defects are fixed. No observed safe digit-mapping
  implementation error is claimed to explain unresolved OCR glyph mistakes.
- Automatic acceptance and manual-review workload did not improve, and runtime
  increased. Development gains do not justify optimistic real-world claims.

### Artifacts and reproduction

- `docs/quality/FIELD-RECOGNITION-V2.md`: full business/engineering report.
- `docs/quality/recognition-v2-comparison.json`: per-field comparisons and every
  remaining miss, source raw text, label, selection reason, and category.
- Six immutable final `recognition-v2-{regression,development,holdout}-
  {baseline,optimized}.json` reports, plus development experiments.
- Freeze manifests and the new development/holdout images/annotations.
- `tests/recognition_benchmark.py`: repeatable pinned-baseline/current actual-OCR
  runner; `tests/build_recognition_datasets.py`: deterministic creation into a
  new directory only. Never regenerate over frozen annotations.

Example (after setting `TESSERACT_CMD` as above):

```powershell
.\.venv312\Scripts\python.exe -B -m tests.recognition_benchmark `
  --dataset tests/fixtures/recognition_v2/holdout/annotations.json `
  --output docs/quality/holdout-reproduction-new.json
```

Use `--baseline-commit 37f2bf908acd84515cd8481cb856482e37f215bb` for the pinned
baseline. Output paths must be new. No private-image discovery, external processing,
software installation, persistent system changes, or critical-policy relaxation
occurred. Further tuning must use another untouched evaluation set or explicitly
declare this holdout reused. **Real-card accuracy, confidence calibration and
production readiness remain unverified.**

## Document geometry and localization audit

Full capability/function/test mapping, measured results, limitations and commands:
[`docs/quality/DOCUMENT-GEOMETRY-AUDIT.md`](../docs/quality/DOCUMENT-GEOMETRY-AUDIT.md).

- Opt-in `document_geometry.py` / `localization_audit.py`: boundary prototype,
  transforms, registration, label-independent geometric assignment with
  contradiction withholding, six-stage debug, exact crops and inverse provenance.
  Existing V1/V2 business extraction and acceptance remain unchanged.
- Offline annotation workflow: `docs/tools/annotate-card.html`; source-bound
  private manual corners and separate value/label ROIs. Interactive end-to-end
  browser testing remains outstanding.
- New controlled fixtures, benchmark and tests: `tests/build_geometry_fixtures.py`,
  `tests/geometry_benchmark.py`, `tests/test_document_geometry.py`.
- Corrected synthetic run: 13/13 valid localized, 3/3 invalid/unsupported rejected,
  corner error 5.40 pixels, ROI IoU .9751, assignment 115/115. Whole-image
  oracle-associated exact match 66/115; automatic/ground-truth/preprocessed
  ground-truth crops each 111/115. Plates remain 0/4 even with correct geometry.
- Initial failed registration run and corrected measurements/debug images both
  preserved under `docs/quality/geometry-audit-*`.
- Actual-Tesseract full suite: **78 run, 77 passed, 1 POSIX-only skip**.
  Hash verification: zero mismatches for 23 frozen V2 implementation files and
  18 new geometry fixture files.
- Only the two approved real paths were processed locally. Both private audits
  safely abstain on ambiguous/tight-crop boundaries; no real crops were invented.
  Real body/serial positions, corners, ROIs and transcribed truth remain missing.

**Real localization/accuracy, calibration and production readiness remain blocked.**
Await verified private annotations before extending real-template claims or
resuming recognition optimization.

## Real template registration and annotation-tool verification

**Tool verified in attached Chromium; real reference definition and automatic
registration await owner input/visual approval.** Exact instructions and gate:
[`docs/quality/REAL-TEMPLATE-ANNOTATION-REVIEW.md`](../docs/quality/REAL-TEMPLATE-ANNOTATION-REVIEW.md).

Changes:

- Reworked `docs/tools/annotate-card.html` and added `annotate-card.js`: local
  image load, corner selection/drag/numeric adjustment, zoom/pan, perspective and
  rotated canonical previews, separate value/label ROIs, movement/resizing,
  normalized edits, field/profile selection and source-bound JSON import/export.
  Stale geometry clears regions; imports always clear verification.
- Fixed pixel-center preview sampling and a native outside-canvas release defect
  that could leave ghost edits. Native pointer drawing/movement/resizing now
  release correctly.
- Added local approval previews, individual PNG links and contact sheet;
  `localization_audit.save_debug` now also saves `07-field-contact-sheet.png`
  when registered. Unregistered captures get no invented crops/contact sheet.
- Unapproved versioned template definition export contains canonical size/ratio,
  explicit printed-label landmarks, normalized ROIs and recognition profiles,
  with no field values, OCR, filenames or source hashes. It is not admitted to the
  operational registry; automatic registration is disabled pending approval.
- Added browser checks, machine-readable results and a **synthetic UI-serialization
  example only**, not a real layout:
  `docs/tools/annotation-tool-checks.js`,
  `docs/quality/annotation-tool-browser-results.json`,
  `docs/quality/annotation-tool-synthetic-template-export.json`.

Executed verification:

- **44/44** deterministic assertions in actual Chromium: geometry/coordinates,
  source resolution change, 90/180/270 rotation pixels and ROIs, CSS resizing,
  scrolling, editing, import/export, invalid source/ROI rejection and local
  previews. DOM coordinate tests use a capture-only shim; separate native browser
  clicks/drags exercised real canvas pointer capture/release.
- Preview/crop boxes match Python ties-to-even pixel rounding, including fractional
  coordinates; empty pixel crops are refused rather than silently exported.
- Native annotation/template downloads completed, and the actual downloaded
  annotation reimported through the file input with verification cleared.
  Local resources only; no observed HTTP/HTTPS requests, no production console
  errors. Real images were not passed into browser automation.
- Full actual-Tesseract suite rerun: **78 run, 77 passed, 1 POSIX-only skip**,
  82.004 seconds in the final run. First run had one Windows socket abort in the existing Swagger
  auth test; preserve this intermittent failure in the test record.
- Frozen hash check: **23 V2 implementation files and 18 geometry fixture files,
  zero mismatches**. Tesseract, acceptance policies and operational registry
  unchanged.

Fresh real diagnostics are private under the previously approved root:
`rear-template-review-20261205/` and `front-template-review-20261205/`.
Only `rear.jpg` and `front.jpg` were processed. Both safely abstain on ambiguous/
tight-crop boundaries; later stages explicitly unavailable, zero field crops.

**Owner action:** use the local tool to verify the back reference corners,
orientation, side/alignment, nine ordered value regions and actual body/serial
positions. Save `rear-reference.geometry.v1.json` and the unapproved template draft
under the private geometry-debug root. Review the overlay, every crop and contact
sheet, then provide only the saved path and visual approval/corrections.

No real template is finalized or invented. Automatic real registration and its
rotation/margin/resolution/skew/perspective/placement/partial/unsupported tests
remain blocked until verified reference definition. Transformed-reference
robustness will not count as independent real-card validation. Other sample
images remain unauthorized and unopened. **Stop at owner visual approval gate.**

## Automatic card image normalization

**Executable stage and ROI-only workflow implemented; real-reference acceptance
blocked. No normalized real rear-reference image was generated.**
The prior manual-corner workflow is not a workaround for this task.

Details/commands/limits:
[`docs/quality/AUTOMATIC-NORMALIZATION.md`](../docs/quality/AUTOMATIC-NORMALIZATION.md).
Evidence: `docs/quality/normalization-verification.json`.

Implementation:

- `vehicle_ocr/image_normalization.py`: reusable `normalize` callable and CLI,
  bounded EXIF decode, conservative boundary detection, observed external-edge
  line refinement, automatic global printed-label cardinal orientation, skew/
  perspective correction, configured aspect policy and one final resampling.
  Original bytes/hashes and forward/inverse transforms retained. No ROI, manual
  corners, per-image pose override, field values or template registry inputs.
- `document_geometry.detect_boundary` gains optional working-resolution/edge
  guard parameters; existing defaults/legacy behavior remain unchanged.
- Known renderer profile: 1600×1200 / 4:3, synthetic only. Provisional default:
  1600×1000 / 8:5 **canvas**, not official physical dimensions. Unknown card ratio
  permits near-rectangular isotropic fitting only; uncertain perspective rejects.
- Existing annotation tool defaults to normalized-PNG ROI-only mode. Geometry
  controls hidden/disabled; no second warp. Load, select field, draw/move/resize,
  preview and export `normalized-card-rois/1` relative to normalized dimensions.
  No real field coordinates were defined.
- `tests/test_normalization.py`: nine new unit tests.
  `tests/normalization_benchmark.py`: immutable additional captures, real local
  Tesseract orientation, independent geometry and printed-ink measurements.

Executed results:

- Final synthetic benchmark: **16/16** valid normalized, **4/4** invalid/
  incompatible cases rejected; orientation and 1600×1200 dimensions **16/16**.
  Includes margins/placement, cardinal/EXIF rotations, 7-degree skew, perspective,
  half/double resolution, tight complete and incomplete captures.
- Mean/max renderer row-center displacement **.029/.312 px**; actual printed-label
  ink-centroid displacement **.075/.846 px**; minimum boundary IoU **.999690**.
  These are repeated synthetic content, not independent real-card accuracy.
- Original-vs-normalized images and montage:
  `docs/quality/normalization-synthetic-v2/`; initial run preserved in `-v1/`.
  Final executable smoke output: `docs/quality/normalization-cli-smoke/`.
- Actual Chromium: **18/18** normalized ROI-only checks and **44/44** legacy checks
  passed. Unchanged input pixels, geometry lock, ROI schema/import/crops tested;
  no observed HTTP/HTTPS requests and zero console errors. Only synthetic images
  entered browser automation.
- Final full actual-Tesseract suite: **87 run, 86 passed, 1 POSIX-only skip**,
  **92.004 seconds**. Earlier failed run caught an image/text normalization module
  naming collision; corrected by moving the image implementation and restoring
  the original text module exactly. Do not count that failed run as a pass.
- Hash verification: zero mismatches for **23 frozen V2 implementation files**,
  **18 existing geometry fixture files**, **21 new normalization fixture files**.
  OCR, text normalization, validation/acceptance policies and operational registry
  unchanged. The frozen API pipeline has not been silently switched to unapproved
  real geometry.

Real-reference blocker:

- Only approved `rear.jpg` and `front.jpg` were processed. Both return
  `background_or_tight_crop_ambiguous`; output path is `null`.
- Final private diagnostics:
  `C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-normalization-final-20261206\`
  and sibling `front-normalization-final-20261206\`. Original bytes, explicit
  rejected comparison and metadata saved; **no `normalized.png` exists**.
- Physical card corners cannot be inferred from file bounds. No real transformed
  consistency/accuracy claim, guessed physical ratio, invented normalized image
  or manually selected geometry was substituted.
- To unblock, a newly **explicitly authorized complete near-frontal rear capture**
  with visible external margins is needed, not user corner selection/rotation.
  Arbitrary real perspective additionally needs independently established aspect
  evidence or separately approved further geometry work.

**Task not accepted as complete for real-reference delivery.** Stop before any
real-card ROI definition/extraction. Await reliable authorized input and subsequent
owner normalized-image approval. No dependencies installed, commits or pushes.

## Tight-crop handling and real boundary investigation

Investigated both existing authorized references before requesting another image.
Report: [`docs/quality/TIGHT-CROP-INVESTIGATION.md`](../docs/quality/TIGHT-CROP-INVESTIGATION.md);
machine summary: `docs/quality/tight-crop-verification.json`.

Changes:

- Added `vehicle_ocr/tight_crop.py`, a bounded observed-rounded-outline fallback.
  Complete zero-side-margin cards can normalize from four independently fitted
  corner arcs with consistent in-frame extrema. Surrounding side background is
  no longer universally mandatory. No unconditional file-rectangle fallback.
- Existing external-boundary detection remains first. Normalization version
  `card-normalization/2` retains boundary-candidate rejection evidence.
  Field-independent rectification and provenance are reused.
- Added `vehicle_ocr/boundary_audit.py`: dimensions/aspect, unchanged-policy
  cardinal orientation votes, image-frame/axis-gradient/slanted-gradient/rounded
  candidates, edge proximity, border-contact screen and per-candidate reasons.
  It generates private overlays, edge maps, actual corner/perimeter views, support
  plots, a rejection-reason sheet and a local HTML index.
- No OCR engine/settings, orientation thresholds, field coordinates, validators,
  business acceptance policies or frozen baselines changed. Existing orientation
  probe calculation was exposed for diagnostics without changing its decisions.

Actual results:

- Both real files: **1031×629**, image aspect **1.639110**, upright **0°** with
  four static-label matches versus zero at the other three rotations.
- Neither file establishes a complete closed physical outline. Strong vertical
  candidates do not prove physical material edges; top/bottom gradient supports
  are rear **29.2%/72.5%**, front **53.4%/52.4%**. Bounded slanted search does not
  recover supported horizontal boundaries.
- Mixed corner patches do not establish the four independent corner cutouts
  needed by the supported rounded-outline model. File bounds, readable labels
  and matching image sizes do not independently prove complete-crop provenance.
- Dark-edge screening shows no conclusive glyph clipping. **Do not call the
  images proven incomplete**; they remain complete-vs-incomplete ambiguous.
- Complete zero-margin rounded synthetic captures: **6/6 normalized**, including
  cardinal rotations, half resolution and JPEG. Genuinely clipped captures:
  **5/5 rejected**. Two unproven rectangular cases also reject, including one
  whose renderer completeness is not observable in its pixels.
- Independent synthetic point deviation: **.1214 px maximum**.
  Existing 20-case normalization benchmark: **16/16** valid normalized,
  **4/4** invalid/incompatible rejected, unchanged geometric measurements.
- Focused unit checks **15/15 passed**. Initial assertion-reason mismatch was
  corrected without relaxing production rejection. Full actual-Tesseract suite:
  **93 run, 92 passed, 1 POSIX-only skip**, **98.089 seconds**.
- Hash verification: zero mismatches for **23 frozen V2 source**, **18 geometry
  fixture**, **21 normalization fixture** files.

Final private rear diagnostic index:

`C:\Users\r.rayatnia\Downloads\CarOcr\geometry-debug-20261202\rear-tight-crop-audit-20261206-v3\index.html`

Front: sibling `front-tight-crop-audit-20261206-v3\index.html`.
All detailed real candidate coordinates and sensitive images remain outside Git.
No real image was opened through assistant-facing image/browser tools.

**Evidence-based blocker:** physical extents remain unverified, not merely
background absent. No normalized real rear-reference image exists. After local
evidence review, request an explicitly authorized new rear reference showing the
complete physical outline (external margins or clearly observable full corner
outlines); no manual geometry correction is requested. Stop before real field ROI
definition/extraction. No additional real files, dependencies, commits or pushes.

## Real-card normalization redesign — isolated development comparison (2026-12-06)

**Owner visual-review checkpoint, not production admission or real-card accuracy.**
The later authorized 15-image batch supersedes the earlier request for another
reference. No additional private images were sought.

The original default normalizer was rerun unchanged: **0 accepted / 15 rejected**,
all matching the preceding batch decisions. Its two actually computed rejected
quadrilaterals were separately rendered as experimental hypotheses, not promoted
to operational successes.

Executable experiments and all real images/reports remain outside the repository:

`C:\Users\r.rayatnia\Downloads\CarOcr\normalization-test\results\redesign-20261206`

Open `index.html` there. It has one compact section per input, original/boundary/
rectified/standardized comparisons, A–E method buttons, alternative hypotheses,
collapsed technical metadata and a rear-evidence gallery at identical 1600×1000
canvas dimensions. No review form is required. `REPRODUCE.md` contains exact
commands; `comparison.json` contains complete timings, transforms and evidence.

| Method (15 inputs each) | Inputs with candidate images | Boundary hypotheses | Rendered candidate images | Auto accepted | No usable boundary | Detection seconds* |
|---|---:|---:|---:|---:|---:|---:|
| A — unchanged baseline / its rejected quads | 2 | 2 | 4 | 0 | 13 | 4.479 |
| B — OpenCV contours | 12 | 20 | 25 | 0 | 3 | .388 |
| C — edges + Hough intersections | 13 | 39 | 57 | 0 | 2 | 1.500 |
| D — robust Huber four-edge fitting | 13 | 36 | 53 | 0 | 2 | 2.219 |
| E — combined selection | 14 | 38 | 55 | 0 | 1 | 2.224 |

*Detection includes necessary common preprocessing and upstream detectors:
D is initialized by B/C; E includes B/C/D. Baseline A time is its full unchanged
normalization call. These are not end-to-end timing equivalents. Rendering
seconds respectively: **1.626 / 12.521 / 26.522 / 25.547 / 27.307**.
Shared static-label orientation, feature matching and transformed-copy diagnostics
are separate. The first invocation hit a 120-second harness limit after 13
checkpoints; safe resume preserved incomplete artifacts and completed the last
two. Completed per-method sums exclude wasted interrupted work.

All **194** rendered images are explicitly unverified experimental candidates.
Ambiguous reading direction generates two alternatives, so image counts exceed
boundary counts. B–E have no operational admission path: zero auto acceptance is
an intentional experiment boundary, not a measured classifier failure. A retains
all **15 operational rejections** independently of its four experimental images.
Finite convex in-frame geometry and edge evidence permit rendering; they do not
prove that a proposed quadrilateral is the complete physical card.

Static-print evidence after candidate rectification identifies **12 probable rear
inputs**, with **3 still unclassified**, and establishes a pilot reading direction
for **8 inputs**. Side evidence is not verified layout identity. No cross-card
layout was owner-verified; therefore **cross-card printed-row accuracy remains
unmeasured**. The gallery must not be interpreted as a verified same-layout group.

Measured consistency, not accuracy:

- Four same-photo variations per input: 90° rotation, half resolution, 7° rotation
  with photo margins and a photo-plane perspective transform.
- B/C/D/E had **48/51/52/56 paired detections** out of 60 trials each. Conditional
  median inverse-mapped top-quad IoU: **.9836 / .9187 / .9841 / .9741**.
- Pairs with IoU ≥ .8: **42/34/40/41**. Missing pairs are not successes; E's extra
  coverage does not demonstrate more stable or more correct boundaries.
- **68** same-source interior-texture comparisons had at least 20 geometrically
  consistent correspondences. Per-candidate displacement is in the report.
  These are neither independent validation nor cross-card printed-row measurements.

**Provisional recommendation:** use E for the owner's comparison because it offers
the widest candidate coverage, while retaining B's contour and D's fitted-edge
alternatives and C's fallback. Do not select a production winner from coverage.
Contour envelopes can miss perspective; Hough can select print/background lines;
Huber fitting inherits its seeds; combined agreement can reinforce shared mistakes.
Full tight-crop completeness, severe perspective and consistent real printed-field
positions remain unverified. Opposite-edge aspect estimation is not a known metric
card ratio; identical canvases alone cannot establish reusable field alignment.

Template alignment may help only after same-layout references are verified.
Segmentation may help clutter/low contrast but needs separately approved models
and evaluation. Neither was downloaded or integrated; simpler outputs go to the
owner first.

Executed verification:

- Initial synthetic checks **5/5 passed**; final checks **6/6 passed**, including
  PIL orientation-transfer convention.
- All **15 sample records**, **194 candidate images**, **75 method panels** and
  **1,233 local asset links** verified. Canvas sizes, convex in-frame quads and
  invertible transforms passed; metadata is collapsed by default.
- Finalization corrected a future quarter-turn orientation-transfer sign in the
  private runner; parity checked all **194** existing candidate angles, none
  affected. No existing image or detector decision changed. Initial report and
  experimental hashes are preserved with a finalization audit.
- **0 sample/evaluation errors** in completed records. Original copies/input hashes,
  baseline fingerprints and **23 frozen V2 source hashes** remained unchanged.
- Owner-approved OpenCV **4.12.0.88** and NumPy **2.2.6** installed only into this
  private experiment's `experiment-deps`, not the project environment. No models.
- No production source/configuration, Tesseract settings, OCR optimization, field
  ROIs, validators, acceptance policies or frozen baselines changed. No commits,
  pushes, deployments or external image processing. Only this status document
  changed inside the repository for this task; prior user changes are preserved.

**Stop here for owner image review.** No production promotion, field ROI definition
or field extraction is authorized by these experimental results.

## Prepared rectangular rear-card annotation session (2026-12-06)

Owner requested a ready-to-use annotation interface after the comparison.
Added `docs/tools/rectangular-roi.html`, `rectangular-roi.js` and the loopback-only
`serve-annotation-session.py` as a simplified normalized-only companion to the
existing editor. `annotate-card.html` links to it; previous legacy behavior/code
and prior uncommitted changes are preserved.

Private prepared session:

`C:\Users\r.rayatnia\Downloads\CarOcr\normalization-test\results\redesign-20261206\annotation-session-20261206`

- Selected existing `sample-011 / E-1-r0` after a redacted outline/layout comparison,
  considering outline, background, visible content footprint and glare rather
  than detector ranking alone. Its exact **1600×1000** standardized PNG bytes,
  normalization method/configuration, transforms and provenance are preserved.
  Selection remains **pending owner visual approval**, not proven completeness
  or a production-accepted reference.
- Image auto-loads. All **11 owner fields are undefined**, with no preassigned
  coordinates. No corner/crop/rotation/perspective/dimension controls are exposed.
- Left-button rectangular drawing in four directions, click selection, movement,
  eight resize handles, bounds enforcement, independent dimensions, redraw,
  delete, undo/redo, next-undefined advancement, absent status, zoom/fit, Alt-pan,
  selected-only display and exact source-pixel crop preview.
- Reading orientation is a separate per-field property. Coordinates are integer
  normalized-image pixel edges `{x,y,width,height}`, independent of display scale.
- Save writes versioned JSON under the private session's `annotations/` and
  downloads another copy. Latest saved annotation automatically reopens; explicit
  JSON reimport is supported. Template drafts omit source bindings and values,
  and remain operationally unapproved.
- `launch.ps1` starts the private server/browser or reopens the matching live
  session. The prepared real session was opened in the owner's browser with
  zero console errors, zero off-origin requests and no owner coordinates assigned.

Verification actually executed:

- `docs/tools/test-annotation-session.py -v`: **6/6 synthetic contract tests passed**.
- `rectangular-roi-checks.js` in Chromium: **53 assertions passed** using a separate
  synthetic image/session, covering all four directions/live preview, all eight
  handles, bounds/zero-size refusal, movement/history, absent status, auto-advance,
  zoom/layout resizing/pan/display scaling, exact crop pixels, orientation separation,
  JSON export/reimport/persistence and unauthorized-save refusal.
- Native trusted mouse drag separately matched captured source-pixel pointer
  positions exactly and released pointer capture; saved synthetic fields restored
  on browser reload. No regression-test coordinates were placed on the real card.
- One auto-advance defect found during testing was corrected before handoff.
- Private verification confirms reference bytes and production source hashes
  unchanged. Reusable templates exclude private source bindings and field values.
  Launcher reopening was executed successfully against the live session.

No normalization, OCR/Tesseract, field extraction or operational-policy changes.
No new dependencies, commits, pushes or additional private-image searches.
**Stop and wait for owner rectangular field annotations.**

## Exact owner ROI application — provisional visual review (2026-12-06)

Validated the explicitly supplied owner export without changing it:

`C:\Users\r.rayatnia\Downloads\CarOcr\annotation-20261206T132517124661Z-f07bccfa.json`

- Schema, reference PNG identity, original source hash, rear side, template ID/
  version, **1600×1000** canonical dimensions, normalization method/configuration
  and field identifiers match the prepared session. Canvas aspect is **1.6**;
  physical metric aspect remains unverified.
- **7 defined in-bounds rectangular fields**, **4 explicitly not present**
  (`capacity`, `fuel_type`, `body_number`, `serial_number`), **0 incomplete** fields.
  All field reading orientations are **0°**.
- `system` and `type` overlap by **403×4 pixels**. Reference approval remains
  `pending_owner_visual_approval` in the authoritative file. No pre-existing
  owner-verified cross-card layout mapping exists.
- Reported these findings before application. Owner explicitly selected
  **proceed with provisional review**, retaining exact coordinates and pending
  approval rather than claiming verified compatibility.

Private output:

`C:\Users\r.rayatnia\Downloads\CarOcr\normalization-test\results\redesign-20261206\roi-template-review-20261206`

`index.html` was opened in the owner's browser. Reopen using `launch-review.ps1`
in that folder. Exact generation command and output structure are in `README.txt`.

- **1 reference + 7 provisional other rear candidates** displayed. All share the
  E configuration, 1600×1000 canvas and isotropic-canvas aspect policy. Exact
  selected submethods are labeled individually; reference plus two other images
  share the reference submethod. No layout or normalization difference is hidden.
- **7 excluded inputs:** 4 unresolved reading orientation, 2 without established
  rear-side evidence, 1 without an E boundary candidate. Existing unsuccessful
  samples and all prior outputs were preserved.
- Created normalized image copies, all-box overlays, individual field crops,
  per-card contact sheets and a field-by-field comparison view.
  **56 crops** use the exact integer owner rectangles, without shifting, scaling,
  registration or per-image corrections.
- Fields marked absent produce no inferred box/crop. That status belongs to the
  reference annotation and does not assert absence on every other candidate.
- Non-OCR texture matching outside defined value rectangles provides diagnostic
  displacement only. Most comparisons lack sufficient matches; the one with
  12 consistent matches covers a narrow part of the card. No whole-card alignment
  or correct value localization is established.

Verification actually executed:

- **3 synthetic overlap checks**; **56 exact crop dimension/raw-pixel comparisons**;
  source PNG hash parity and **264 local asset-link checks** passed.
- Browser: **128 image elements decoded**, **16 full-card images** at consistent
  canonical/display dimensions, reference-first order, working field comparison
  navigation and collapsed metadata.
- **73 captured loopback requests**, **0 failed/off-origin requests**, **0 console
  errors**. Private image pixels were not returned through browser tools.
- Original annotation JSON, existing candidate images/metadata and production
  Python source hashes remained unchanged.

Only this status document changed inside the repository for this task; validation/
application scripts, reports and sensitive crops remain private outside Git.
No OCR/Tesseract execution, normalization changes, field-coordinate adjustments,
operational-policy changes, dependencies, commits or pushes.

**No other image is yet verified compatible; no field-localization success is
claimed. Stop for owner visual approval before any OCR extraction.**

## Multi-template classification experiment and registry proposal (2026-12-07)

Owner identified wire-type and QR-type rear-card families after ROI comparison.
Implemented an **isolated experimental stage**, not an operational pipeline change:

- Reusable implementation/tests: `docs/experiments/template_classification/`.
- Proposed architecture:
  [`docs/architecture/MULTI-TEMPLATE-CLASSIFICATION.md`](../docs/architecture/MULTI-TEMPLATE-CLASSIFICATION.md).
- Private source-bound selections, images, banks, registry and review data:
  `C:\Users\r.rayatnia\Downloads\CarOcr\template-classification-test\results`.
- Actual review: `run-20261207\index.html`; reopen with that folder's
  `launch-review.ps1`. Exact reproduction commands are in its `README.md`.

Visual investigation found positive segmented contact-pad graphics and QR-like
panels, not a rule that missing QR means wire. Contact material/wire technology
is not independently verified. Static printed-label bands are matching landmarks,
not new field rectangles. QR/barcode payloads and variable field values are not
classification inputs. A colored/stamped header region is separately flagged as
a possible overlay/additional printed variant, not asserted to be a third layout.

All **15 unique source files / 194 normalized candidates** were evaluated;
**8** sources have rear evidence and an orientation-established candidate.
Different photos may still depict the same physical card. Candidate counts are
never treated as independent cards. All original operational baseline rejections
remain unchanged; the **1 experimental no-candidate failure** is reported
separately from classification uncertainty.

| Method | Wire proposals | QR proposals | Ambiguous/unknown | Normalization failure | Measured seconds |
|---|---:|---:|---:|---:|---:|
| A — OpenCV QR geometry, no decoding | 0 | 4 | 10 | 1 | 12.371 |
| B — independent finder triples/contact motif | 1 | 2 | 11 | 1 | .874 |
| C — static-print region matching | 1 | 1 | 12 | 1 | 1.244 |
| D — combined positive evidence, can abstain | 1 | 3 | 10 | 1 | 14.491 inclusive |

D fusion alone: **.0011 seconds**. Inclusive D includes A/B/C. Timings exclude
file I/O/resizing, original-photo QR diagnostics and reference sensitivity work.
Full method status/family agreement: **5/15 sources**, including shared
abstentions/failure; some disagreement: **10 sources**. D status/family signatures
vary across candidates on **10/14 sources with candidates**.

**Important limitations, surfaced in the review:**

- C's two identified source families are prototype self-matches, not demonstrated
  cross-card layout generalization. C/D remain stable on the ten same-reference
  self/shift/lighting/blur/half-resolution probes, but those are not independent
  validation.
- The exact annotated reference's A/B QR results are **Unknown**. C matches its
  own reference; other normalized candidates from that source provide A/B QR
  clues. No claim is made that the exact PNG's QR was successfully detected.
- B finds a positive contact motif on another source, which has contradictory A
  evidence; D abstains. QR geometry can produce misleading proposals on bad crops.
- No classification accuracy, calibrated confidence or operational winner is
  claimed. Retain independent A/B evidence and D abstention for review; C needs
  owner-confirmed references and independent cross-card evaluation.

Registry proposal:

- Draft IDs `rear-wire-candidate-v1` and `rear-qr-candidate-v1`, pending owner
  family/printed-layout confirmation. Family, side and layout are separate.
- Generic ID/version/dimensions/aspect/normalization/features/reference/ROI-binding/
  verification metadata. More layouts can be registered without changing OCR or
  validation. Physical aspect remains nullable.
- Existing `vehicle_ocr/templates.py::TemplateRegistry` is unchanged. The draft
  companion cannot perform operational lookup or enable templates; it does not
  weaken approved-reference, alignment or field/label ROI requirements.
- Existing owner annotation is **proposed for the QR draft** without renaming or
  migration. Exact seven rectangles, four absent fields, reading angles, reference
  hash, normalization config, pending approval and 4-pixel overlap are preserved.
  The wire draft has **no copied field ROIs**.
- Provisional references: existing wire-appearance prototype and exact annotated
  QR-appearance reference. Both suitability decisions await owner confirmation.

Review page was opened in the owner's browser with separate wire/QR/unknown/
normalization-failure groups, originals, normalized/evidence images, per-method
results and collapsed details. Owner can confirm/correct family, mark unknown,
name a new printed variant and mark the selected normalized image unsuitable.
ROI association and reference suitability have separate approvals. JSON export
contains only explicitly reviewed records plus an unreviewed list; it never
activates templates. No real owner labels were filled by the agent.

Executed verification:

- **17/17 tests passed:** 14 synthetic classification/registry tests and 3 existing
  operational-registry regressions. Includes QR/contact positives, ordinary square/
  barcode distractors, absent/unreadable evidence, conflicts, unknown/unsupported/
  failed cases, candidate aggregation, ID lookup/extensibility and activation refusal.
- **17 actual-browser synthetic UI assertions passed**; JSON download completed.
  Confirmation, correction, unknown, additional variant, unsuitable candidate,
  source identity, independent ROI/reference approvals and export were exercised.
- Real review: **15 unique source sections**, **46 decoded image elements**,
  collapsed metadata, no preapproved classifications/associations/references;
  **48 loopback requests**, **0 failed/off-origin requests**, **0 console errors**.
- **91 local asset links**, all **194 candidate identities**, source copies and
  owner annotation parity verified. Classification patches lie outside all seven
  defined reference value rectangles.
- Original input/candidate PNGs, annotation bytes/fields/status and production
  sources/registries unchanged. **23 frozen source hashes** and **18 frozen
  baseline hashes** match. No OCR/Tesseract execution was needed or performed.
- Reused previously approved isolated OpenCV/NumPy; no installations or models.
  Source-bound prototype choices were moved to explicit private input data after
  execution; the classifier implementation/parameters/decisions were not changed.

No second-template ROI annotation, normalization redesign, canonical field changes,
validation/policy changes, operational activation, commits, pushes or deployment.
**Stop for owner confirmation of families, printed layouts, ROI association and
the second-layout reference before any further annotation or OCR work.**

## Targeted metallic contact-chip versus QR experiment (2026-12-07)

Owner clarified that the historical `wire` family is a visible SIM-like metallic
contact chip, **not** a thread, antenna, wire or decorative line. Canonical IDs
`wire`, `qr`, `unknown` are retained; no migration or historical-result rewrite.

Reusable implementation: `docs/experiments/localized_chip_qr/`.
Design/measurement rationale:
[`docs/architecture/LOCALIZED-CHIP-QR-CLASSIFICATION.md`](../docs/architecture/LOCALIZED-CHIP-QR-CLASSIFICATION.md).

Private output:

`C:\Users\r.rayatnia\Downloads\CarOcr\template-classification-test\results\localized-chip-qr-20261207`

`index.html` was opened in the owner's browser; `launch-review.ps1` reopens it.
Exact reproduction/test commands and detailed limitations are in its `README.md`.
Sibling `localized-chip-qr-calibration-20261207` holds private measured extents,
redacted location inspection, color statistics and shared-window derivation.

### Common search region and detectors

Five representative existing chip/QR extents span `[144,298,443,542]` on the
1600×1000 canvas. Padding 48/40 pixels and outward rounding produces:

- pixel `{x:90, y:250, width:410, height:340}`;
- normalized `{x:.05625, y:.25, width:.25625, height:.34}`.

This is a fixed **classification-only** region, separate from field ROIs and
pending owner visual approval. No per-image shifts or card normalization changes.

A uses local OpenCV QR geometry, nested finder triples, contrast and two-axis
matrix texture under grayscale/CLAHE/Otsu/adaptive/scaling variants. No payload
decoder is called; single squares/barcodes/dark blobs alone are insufficient.

B uses observed warm/pale metallic HSV/LAB characteristics, connected components,
size/shape and internal contact-pad dividing lines/intersections. Color alone is
insufficient. LAB adapts to border tint; dark contact contours can propose regions
when warm backgrounds merge color masks. Thin-divider contrast and short segments
were corrected during synthetic/calibration checks before freezing the detector
for the full run. Neither missing QR nor arbitrary yellow/orange implies chip.

Both positive → ambiguous; neither → unknown. Side/orientation uncertainty is
preserved separately and blocks source-level promotion. No exact printed-layout
identifier or field ROI is selected.

### Actual source-level results

**15 source files / 194 normalized candidates**; **8** rear sources have established
orientation. Candidate results are not independent cards.

| Method | Chip (`wire`) | QR | Ambiguous/unknown | No normalized candidate |
|---|---:|---:|---:|---:|
| Previous combined D | 1 | 3 | 10 | 1 |
| Localized QR only | 0 | 3 | 11 | 1 |
| Localized chip only | 4 | 0 | 10 | 1 |
| Localized combined | 4 | 3 | 7 | 1 |

Combined detail: **4 chip / 3 QR / 6 ambiguous / 1 unknown / 1 normalization
failure**. All six ambiguous sources have unresolved side/orientation, and some
also have conflicting positive detections within/across unsuitable candidates.
Five source-family proposals differ from the preceding experiment. Candidate
decisions vary on **9/14 sources with candidates**.

The exact owner-annotated reference's primary candidate now has positive **local
OpenCV QR geometry**, without C's static-label self-match. A washed-out feature
stays unknown rather than being assigned chip from absent QR.

Detection work over 194 candidates: **38.112 s QR / 2.077 s chip**, approximately
**40.190 s combined**; excludes I/O/rendering/sensitivity probes. HSV supports
**63** and LAB **39** candidate-level chip detections using shared geometry
proposals. Those are support counts, not accuracy or confidence probabilities.

35 sensitivity probes comprise 5 base crops plus 30 copies with dark lighting,
warm/cool white balance, blur, simulated reflection stripe and half resolution.
**24/30** transformed copies retain base family; warm balance **5/5**, reflection
stripe **3/5**. These same-photo checks are not independent validation.

**Remaining limitations:** faint/washed-out metal, glare, blur, wrong normalization
and misplaced feature windows can yield abstentions. Some bad matrix-like crops
also create false chip evidence; contradictory/uncertain cases remain visible.
No owner-confirmed per-source labels were supplied, so **no accuracy is claimed**.
Seven established family proposals versus four previously is coverage, not proven
improved accuracy. No operational integration is justified by these numbers alone.

### Visual delivery and verification

Crop-first page groups chip/QR/ambiguous/unknown/normalization-failed sources.
Per source it provides original/normalized/common-window views, enlarged local
crop, QR/chip/divider overlay, HSV/LAB/union masks, previous/new results and reasons.
When another candidate supplies positive evidence it is explicitly shown.
Owner can confirm/correct family, mark ambiguous/unknown or unsuitable, approve
the shared search window and export JSON. No real owner labels were filled.

Executed checks:

- **11 localized synthetic detector tests passed**, including chip/QR positives,
  yellow rectangle/logo, colorless grid, barcode/square negatives, conflicts,
  unknowns, fixed crop mapping, bounds, candidate disagreement and white balance.
- Re-ran the existing **17 classification/registry tests**, including 3 operational
  registry regressions: all passed. **28 total unit/regression tests passed**
  across the localized and preceding classifier suites, without field OCR.
- **16 actual-browser synthetic assertions passed**, with completed JSON download;
  confirmation/correction/ambiguous/unknown, canonical `wire`, suitability, search
  approval, identity, roundtrip and non-activation were exercised.
- Verified **17 exact 410×340 search crops**, **51 exact segmentation masks**,
  all **194** candidate mappings and **206 local asset links**.
- Real browser: **15 unique source sections**, **128 decoded image elements**,
  all five groups, collapsed details, no preapproved labels/window; **131 local
  requests**, **0 failures/off-origin requests**, **0 console errors**.
- Existing owner field annotation, all original/candidate PNGs and operational
  sources/registries unchanged. **23 frozen source / 18 frozen baseline hashes**
  match. Final detector/threshold hash matches the pre-run freeze.

No field OCR/Tesseract execution, new dependencies/models, normalization edits,
field ROI changes, canonical family migration, operational activation, commits,
pushes or second-template annotation.
**Stop for owner search-window/family approval before integration or further ROI work.**

## Chip/QR refinement — owner-confirmed regression (2026-12-08)

The owner approved the common 1600×1000 search rectangle `(90,250,410,340)`
and confirmed the four chip and three QR source labels. Preserved these seven
labels by source hash. The existing detector, normalization and field annotation
remain unchanged. No ground truth was assigned to the remaining sources.

- Implementation: `docs/experiments/localized_chip_qr/refinement.py` and
  `run_refinement.py`; exact commands in
  [`REPRODUCE-REFINEMENT.md`](../docs/experiments/localized_chip_qr/REPRODUCE-REFINEMENT.md).
- Pre-run failure analysis covers each previously uncertain source in
  [`REFINEMENT.md`](../docs/experiments/localized_chip_qr/REFINEMENT.md).
  Candidate angles, boundary support, crop contrast, highlight measurements,
  detector clues and competing candidates are recorded in the private report.
- Evaluated all **15 sources and 194 existing candidates** in **54.09 s**
  through artifact generation. Compared separate QR representations/providers
  and separate chip color, component, geometry and enhancement variants.
- **0 new proposals** after the existing side/orientation and conflict gates:
  **4 chip, 3 QR, 6 ambiguous, 1 unknown, 1 normalization failure**.
  All **7/7 owner labels** are pinned with **0 mismatches** in delivered results.
  The unpinned rule would abstain on two confirmed QR cases (007 and 011),
  without assigning the opposite known family. No independent accuracy claim.
- Adaptive thresholding adds QR clues before gating, but neither resolves
  orientation nor validly repairs a partial card. Illumination normalization
  introduces conflicting chip evidence on confirmed QR 011. Color-only
  support would also include a confirmed QR source. No variant is recommended
  to replace the current proposal logic. No correlated-candidate voting.
- Private output opened in the owner's browser:
  `C:\Users\r.rayatnia\Downloads\CarOcr\template-classification-test\results\chip-qr-refinement-20261207\index.html`.
  Reopen with `launch-review.ps1` in the same folder. `findings.md` summarizes
  method results; `refinement-results.json` has per-method raw gains/losses and
  timings. The page orders uncertain sources before regressions and exposes
  separate owner family and feature-recognizability inputs with JSON download.
- Verification: **35 detector/regression tests passed**; **6 browser checks**
  on a synthetic fixture including JSON payload and completed download.
  Verified **17 exact crops**, **646 distinct local assets**, and unchanged
  source/candidate/annotation/frozen hashes. Real review decoded **68 primary
  image elements**; **71 loopback requests** with **0 failed/off-origin requests
  and 0 console errors**.

No new dependencies, OCR, field or search ROI edits, classifier activation,
commits or pushes. **Stop for owner review before operational integration.**

## Grayscale texture benchmark — object crop versus full window

- Used the owner-provided attachments as qualitative comparisons. The
  authorized matching-name chip JPEG participates as an existing confirmed
  source. The QR attachment was not available as a local raster; measured
  QR comparisons use the existing confirmed QR sources. No extra source was
  counted or searched for.
- Evaluated all **15 sources and 194 candidates** using the unchanged
  `(90,250,410,340)` search rectangle. A–D test edges, LBP, FFT and component
  structure independently. E combines equally weighted method distances
  including drop-one tests; F requires agreement with existing finder or chip
  color-plus-geometry evidence. A–E and object localization use grayscale.
- Used one prior primary candidate per source, entire-source exclusion for each
  confirmed fold, and no label override or correlated candidate voting.
  Published source/candidate decisions, timings, feature charts and
  transformed-copy stability. All comparisons are development-only.
- Full E: **1/7 correct, 1 wrong, 6 lost**; proposes chip on the previously
  unknown source, unverified, with no confirming evidence in F. Object E:
  **5/7 correct, 0 wrong, 2 abstentions, 0 new gated proposals**. F retains
  **1/7 full or 4/7 object**, with zero wrong and zero new. Object E abstains on
  two previous chip results. One normalization failure stays separate.
- Primary localization succeeds on **10/14** normalized sources and
  **73/194** candidates. Object Canny density separates the six measured
  labeled objects in this run; full-window density, object LBP, high FFT
  energy and component count overlap. Texture is a useful diagnostic but a
  poor replacement on this set. A new optimization cycle or ML training is
  not justified on these samples.
- Reusable implementation and commands:
  [`REPRODUCE-TEXTURE.md`](../docs/experiments/localized_chip_qr/REPRODUCE-TEXTURE.md).
  Private report opened in owner browser:
  `C:\Users\r.rayatnia\Downloads\CarOcr\template-classification-test\results\texture-benchmark\index.html`.
  Reopen via `launch-review.ps1`; see `findings.md` and `texture-results.json`.
- **4 focused tests** passed, **253 input/freeze hashes** matched, and **161
  local assets** verified. Chromium decoded 45 primary views across 15 unique
  source sections, with eight charts and zero failed/off-origin requests or
  console errors. Wall time through artifacts **12.04 s**.

No new dependencies, OCR, normalization or ROI edits, models, or activation.
**Stop for owner review.**

## Zero-shot CLIP benchmark — readiness gate

- Assessed Windows 11 / Python 3.12.10 on a Core i5-14600K, Intel UHD 770,
  31.72 GiB usable RAM and 294.65 GiB free disk. PyTorch/torchvision are absent
  from the project environment; CPU-only execution is proposed.
- Proposed official OpenAI CLIP `ViT-B/32`, code revision
  `d05afc436d78f1c48dc0dbf8e5980a9d471f35f6`, with a 353,976,522-byte verified-size
  upstream checkpoint and isolated PyTorch `2.9.1+cpu` / torchvision
  `0.24.1+cpu`. MIT software terms permit commercial use subject to notice
  retention; the publisher's model card separately treats deployed uses as
  out of scope. Local experimental inference only.
- Hash-matched all 15 source identities and verified ten existing primary
  object crops against the exact normalized image pixels. Grayscale conversion
  keeps the same crop dimensions. Six of seven confirmed source-family labels
  overlap the ten usable crops; confirmed chip `sample-009` has no primary
  object crop. Four usable crops are unlabeled; five sources are unsuitable.
- Assessment:
  `C:\Users\r.rayatnia\Downloads\CarOcr\template-classification-test\results\clip-benchmark\environment-assessment.md`.

**Paused for explicit approval to install isolated dependencies and download
the checkpoint.** No installation, weight download, inference or geometry
change was made.
