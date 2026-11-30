# Field catalog — proposed MVP schema

**Status:** Candidate baseline; labels/types are sample-derived where indicated. No source-image values are reproduced. This is not a complete or official national schema. Unknown semantics and requiredness remain unresolved pending domain-owner approval.

## Requiredness and evidence conventions

- `Optional` below means a field is not mandatory in every API response/card; it does **not** mean extraction is excluded from the candidate MVP. No field is declared universally required because product use cases, card-version coverage, and field semantics are not confirmed.
- A field is returned only when visibly present and in the supported side/layout. Report `not_submitted`, `not_present`, `unreadable`, `occluded`, `uncertain`, or `not_applicable` distinctly. Never infer a value.
- The Persian labels shown are documented in the project’s sample-derived starter catalog. A slash indicates documented alternate label text; it does not establish that both variants occur on a card. Other variants are **unknown**, not guessed.
- `Validation` below is a candidate syntax/consistency check only. Rules, controlled vocabularies, and jurisdictional meanings require domain confirmation. Validation does not prove correctness.
- Criticality is a provisional product risk assessment, not an official classification. “High” means a wrong accepted value could materially misidentify a person, vehicle, or identifier; define policies with the product owner.

## Candidate fields

| Stable key | Persian label / documented variants | Side | Data type | Required / optional | Normalization rules | Candidate validation rules | Criticality / error impact |
|---|---|---|---|---|---|---|---|
| `owner_name` | نام مالک; no other variant established | Front | Text, preserve script | Optional; candidate MVP | Preserve exact raw text and script; no transliteration or inferred completion. Any Unicode normalization only as a separately versioned candidate. | Check presence/legibility and text-region assignment; no authoritative format check established. Do not confuse signature/handwriting with printed name. | High: wrong person attribution / sensitive personal data. |
| `national_id` | شماره ملی / شماره شناسه ملی (cataloged alternatives; semantic equivalence unconfirmed) | Front | Identifier string | Optional; candidate MVP | Preserve raw glyphs and leading zeros; map Persian/Arabic-Indic digits to ASCII only in separate canonical value after policy approval; never numeric-cast. | Candidate character/length checks only after domain source confirms identifier type and rules. No checksum assumed. | High: personal identity mismatch / sensitive personal data. |
| `vin` | VIN | Front | Alphanumeric identifier string | Optional; candidate MVP | Preserve raw text, punctuation and case; safe digit mapping separately; never auto-substitute ambiguous characters or remove leading zeros. | Apply approved syntax/length/character rules as findings only; no “repair” based on format. | High: wrong vehicle association. |
| `plate` | شماره پلاک | Front | Structured object plus displayed string | Optional; candidate MVP | Retain exact displayed composite and separately parsed components with component-level provenance; digit mapping only in separate canonical components. No flattening or inferred missing components. | Parse only after jurisdiction/layout-specific schema is approved; validate component grammar against approved rule version. | High: wrong vehicle identification / downstream matching. |
| `usage` | کاربری | Back | Category/text | Optional; candidate MVP | Preserve raw Persian/Latin form; canonical category only via approved dictionary. | Dictionary membership only when an authoritative vocabulary is supplied; otherwise `not_run`. | Medium: incorrect usage classification. |
| `system` | سیستم | Back | Text/category (undetermined) | Optional; candidate MVP pending semantics | Preserve raw form; no canonical mapping until meaning and vocabulary are confirmed. | No semantic validation until domain definition; basic text-region evidence only. | Medium: wrong technical classification; impact needs confirmation. |
| `type` | تیپ | Back | Mixed-script text/string | Optional; candidate MVP | Preserve raw mixed script and punctuation; no transliteration or model-name correction. | No approved controlled vocabulary. Report only evidence/assignment checks until defined. | Medium: wrong trim/type classification. |
| `model_year` | مدل | Back | String; possible year (unconfirmed) | Optional; candidate MVP pending semantics | Preserve raw text; digit mapping to separate candidate; do not convert calendar/year without approved definition. | Year range/calendar validation only after “مدل” meaning and calendar basis are confirmed. | Medium: wrong model/year assignment. |
| `capacity` | ظرفیت | Back | String or numeric quantity plus unit (undetermined) | Optional; candidate MVP pending semantics | Preserve raw number, script, decimal/separator and any visible unit. Normalize units only after measurement meaning and unit policy are confirmed. | Range/unit checks only after quantity semantics, units, and limits are approved. | Medium: wrong specification; operational impact needs confirmation. |
| `fuel_type` | نوع سوخت | Back | Category/text | Optional; candidate MVP | Preserve raw; canonical category only through approved multilingual dictionary. | Vocabulary membership only after dictionary approval; do not infer from other fields. | Medium: wrong fuel classification. |
| `color` | رنگ | Back | Category/text | Optional; candidate MVP | Preserve raw; canonical color only through approved dictionary; no subjective color inference. | Approved vocabulary check only when supplied. | Low/medium: incorrect descriptive attribute. |
| `engine_number` | شماره موتور | Back | Identifier string | Optional; candidate MVP | Preserve raw script, punctuation and leading zeros; safe digit mapping separately; no ambiguous-character correction. | Exact-match benchmark; syntax/length rules only from authoritative domain source. | High: wrong vehicle/engine identification. |
| `chassis_number` | شماره شاسی | Back | Identifier string | Optional; candidate MVP | Preserve raw script, punctuation and leading zeros; safe digit mapping separately; no ambiguous-character correction. | Exact-match benchmark; syntax/length checks only when documented. **Do not equate with `vin` or cross-compare without domain evidence.** | High: wrong vehicle identification; cross-side mismatch may be consequential. |
| `body_number` | شماره اتاق | Back | Identifier/string (undetermined) | Optional; candidate MVP pending semantics | Preserve exact raw string; safe digit mapping separately; no inferred fill. | No rule established; allow explicit absent/not-applicable only when visually/domain-supported. | Medium/high: wrong identifier; impact and applicability require confirmation. |
| `serial_number` | شماره مسلسل | Back | Identifier string | Optional; candidate MVP | Preserve raw text and orientation/region provenance; safe digit mapping separately; retain leading zeros; no ambiguous-character correction. | Exact-match benchmark; no format rule established. | High: wrong serial identification. |

## Out-of-scope candidate payloads

`qr_payload` and `barcode_payload` are **not required MVP fields**. Optional code detection/decoding may be evaluated separately only after scope and authorization. Store any payload in a distinct adapter/provenance path; treat it as untrusted and never silently use it to overwrite OCR.

## Cross-side policy

Front `vin` and back `chassis_number` remain independent keys and values. No equality constraint is assumed. A cross-side comparison may be enabled only for an explicitly approved card generation and authoritative domain evidence; until then, do not emit an equivalence mismatch finding.

## Result metadata and confidence

Every field observation should carry field key, candidate status, immutable raw OCR text, nullable normalized candidate and normalization version, source side, bounding box/polygon and coordinate frame, candidate alternatives, OCR engine/model/version, raw engine score with documented scale, calibrated recognition confidence when available, field-extraction confidence when calibrated, validation findings/rule versions, and review state. Image quality is attached to image/region, not collapsed into field confidence. See `docs/architecture/API-CONTRACT.md`.
