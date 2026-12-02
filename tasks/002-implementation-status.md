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
