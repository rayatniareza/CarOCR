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
