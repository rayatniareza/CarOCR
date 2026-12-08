# Proposed multi-template classification boundary

Status: **experimental design, not operational integration**. Real layout
identities and reference associations await owner confirmation.

**Owner terminology clarification:** `wire` denotes the visible metallic SIM-like
contact chip, not a wire/thread/antenna. See
[`LOCALIZED-CHIP-QR-CLASSIFICATION.md`](LOCALIZED-CHIP-QR-CLASSIFICATION.md) for the
subsequent localized chip-versus-QR experiment. Historical results remain unchanged.

## Pipeline

`Raw → normalization → template classification → gated registry resolution →
template-specific field localization/cropping → OCR → existing field normalization/
validation`

Image normalization is distinct from normalization of recognized text. No
normalization algorithm, field schema, validator or operational policy changes
are part of this milestone.

## Contracts

Classification input contains source identity, card-side evidence, candidate
identity, normalized dimensions, transformation provenance, orientation evidence,
normalization configuration and quality/admission status.

Classification result contains:

- side (`front`, `back`, or unresolved), independent of family;
- family (`wire`, `qr`, unknown or a future registered family);
- optional specific printed-layout identifier and version;
- method and feature-provider versions;
- supporting and contradictory visual evidence, with source image locations;
- uncalibrated raw measurements (not confidence percentages);
- status: `Identified`, `Ambiguous`, `Unknown`, `Unsupported`, or
  `Normalization failed`;
- reason and timings.

In the experiment, `Identified` means a **provisional positive-evidence proposal**.
It is not owner confirmation, calibrated probability or permission to extract.
Family identification alone cannot resolve a printed layout or its field ROIs.
QR geometry does not establish full-card completeness or layout compatibility.
Absence of QR contributes no positive wire evidence.

## Registry companion and relationship to existing schema

Keep `vehicle_ocr/templates.py::TemplateRegistry` unchanged. Its existing
`template-registry/1` requirements include approved real references, four alignment
landmarks, identification anchors and validated field/label regions. The current
owner rectangle export does not supply all those prerequisites.

An isolated `experimental-layout-registry/1` companion supports:

| Property | Meaning |
|---|---|
| `id`, `version` | Unique versioned printed layout, not merely family |
| `family`, `side` | Separate axes; multiple layouts may share either |
| `canonicalDimensions`, `canvasAspectRatio` | Raster contract |
| `physicalAspectRatio` | Nullable; do not treat canvas ratio as physical evidence |
| `compatibleNormalization` | Configuration and aspect-policy compatibility |
| `classificationFeatures` | Extensible feature-provider identifiers |
| `referenceFeatureRegions` | Static classification landmarks, not data field boxes |
| `reference` | Private reference identity/provenance |
| `associatedFieldRoiConfiguration` | Optional immutable association, not copied coordinates |
| `verificationStatus` | Draft / owner-confirmed / independently validated |
| `operationalEnabled` | **False for every experimental entry** |

`docs/experiments/template_classification/registry.py` provides ID lookup and side
filtering. Operational lookup always refuses; even owner export cannot activate
this registry. No source-bound private registry is copied into the repository.

Adding another reference/layout creates another entry and matching bank. Matching
and evidence fusion operate on registry identities/families, not a hardcoded
two-template `if/else`. New physical feature providers can be added independently.
OCR and data validation continue consuming the same canonical field identifiers.

## Classification methods and limitations

- **A:** OpenCV `QRCodeDetector.detectMulti` / `detect`, no decode calls or payloads.
  Geometry detection can fail with blur, glare, small symbols or bad crops.
- **B:** separate nested-square finder triples and a segmented contact-pad motif
  (colored rectangular panel plus repeated perpendicular internal segments).
  The contact motif is a positive hypothesis for the owner's “wire” family, not
  proof of physical material. A gold region alone is insufficient. Neither
  ordinary barcodes nor a single square are accepted as QR finder evidence.
- **C:** three static printed-label subregions from provisional references, with
  local translational edge-template matching. The reference label strip is outside
  all seven owner-defined value rectangles. QR interiors/barcode payloads are not
  matching landmarks. No whole-card similarity or personal/vehicle values are used
  intentionally; classification-region staticness remains owner-reviewable.
- **D:** generic positive-evidence fusion. Conflicting positive family evidence
  abstains; only consistent static-layout evidence may propose a specific layout.

B's finder geometry is an independent implementation but shares physical QR
structure with A. Their errors are correlated; D does not pretend these are
independent calibrated probability estimates. C uses the same development dataset
as its prototypes and is particularly susceptible to self-match optimism.
Position and size of QR, contact panel and fixed labels are retained as evidence;
row spacing and barcode placement are investigated visually, not promoted to a
validated universal rule. Card color, variable stamps and value content are not
standalone template identifiers.

## Source-level aggregation

Evaluate every existing normalized candidate and report candidate disagreements.
The experimental source aggregator abstains on contradictory positive family
proposals. It may retain a positive family when other candidates abstain, but
reports those abstentions explicitly rather than hiding them.

Source images, not normalized candidates, are the counting unit. Different photos
may still depict the same physical card; physical-card uniqueness is not claimed.
No existing candidate is considered an operationally accepted normalization.
Sources with no candidate stay in `Normalization failed`, separate from
classification unknown/unsupported results.

## Owner ROI association and activation gates

The existing annotation remains immutable under its original identifier. A
separate private association proposes `rear-qr-candidate-v1` for the exact annotated
reference. It preserves all seven boxes, four absent fields, reading angles,
source hash, normalization contract, pending reference approval and the 4-pixel
System/Type overlap. It is not renamed, migrated or assigned to the wire layout.
The wire draft has **no field ROIs**.

Future operational registry resolution requires separate explicit approvals:

1. Owner-confirmed family, specific layout and reference suitability.
2. Compatible, accepted normalization and verified canonical alignment.
3. Layout-specific owner-defined ROIs and cross-card localization review.
4. Existing real-template registry prerequisites and security/evaluation gates.
5. Explicit authorization for operational integration.

None is bypassed by a classifier score or owner family-confirmation export.

## Experiment and verification

Reusable implementation: `docs/experiments/template_classification/`.
Real images, banks, draft registry and review data stay under the explicitly
authorized external `template-classification-test/results` tree.

Test synthetic QR/contact positives, ordinary square/barcode distractors, absent/
unreadable evidence, contradictions, unknown/unsupported/failed cases, candidate
aggregation, registry lookup/extensibility and refusal to activate drafts.
Verify owner export and review UI in a separate synthetic browser fixture before
opening real results. Compare frozen source/fixture hashes and original annotation
bytes before/after. Do not run field OCR.

Primary API references:

- [OpenCV QRCodeDetector geometry methods](https://docs.opencv.org/4.12.0/de/dc3/classcv_1_1QRCodeDetector.html)
- [OpenCV contour hierarchy](https://docs.opencv.org/4.12.0/d9/d8b/tutorial_py_contours_hierarchy.html)
- [OpenCV template matching](https://docs.opencv.org/4.12.0/d4/dc6/tutorial_py_template_matching.html)
- [OpenCV Hough lines](https://docs.opencv.org/4.12.0/d9/db0/tutorial_hough_lines.html)

No claim of official Iranian layout dimensions, wire technology, QR payload
semantics or classification accuracy is derived from these API references.
