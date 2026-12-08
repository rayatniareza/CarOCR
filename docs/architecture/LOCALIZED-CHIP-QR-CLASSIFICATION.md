# Targeted metallic contact-chip versus QR experiment

The owner clarified that `wire` means a **visible SIM-like metallic contact chip**.
It does not mean security thread, antenna, wire or decoration. Retain canonical
family identifiers `wire`, `qr`, `unknown`; no migration is authorized.

This supersedes ambiguous terminology in earlier experimental notes but does not
rewrite historical results. The existing multi-template design still separates
family, side, specific printed layout and field ROI selection.

## Common classification region

Five existing normalized representatives were inspected: three contact-chip
appearances (including a pale low-saturation example) and two QR/matrix appearances.
Observed feature extents span `[144,298,443,542]` in 1600×1000 pixel-edge coordinates.
Padding by 48 horizontal / 40 vertical pixels and outward rounding to 10 pixels
produces the shared rectangle:

- pixel `{x:90, y:250, width:410, height:340}`;
- normalized `{x:.05625, y:.25, width:.25625, height:.34}`.

The exact observations, exploratory proposals and derivation remain private.
This is a **classification landmark**, not a new field ROI, and remains subject
to owner visual approval. No per-image search shifts or normalization corrections
are applied. Bad normalization can move a feature outside this fixed window;
that should remain unknown, not be silently corrected.

## Positive evidence

**A — localized QR:** OpenCV geometry and independently implemented nested-square
finder triples, evaluated under grayscale/CLAHE/Otsu/adaptive variants and scales.
Require sufficient contrast and two-dimensional matrix transitions. A barcode,
single square or dark blob alone is insufficient. White diagnostic quiet-zone
padding is used only for detection; source/crop pixels and stored geometry stay
unchanged. No payload decoder is called.

**B — metallic contact chip:** HSV warm-color and border-adaptive LAB masks,
connected components, contour shape/size, metallic-colored support and observed
internal dividing lines/intersections. A dark contact contour can propose a
component when a warm card background merges the color mask; it still needs
metal color and contact geometry. A yellow rectangle or printed logo alone is
insufficient. Dense matrix texture is not SIM contact-pad geometry.

Observed light-metal HSV saturation spans include approximately 19–27 for the
pale example versus substantially higher values for the golden examples. Broad
development thresholds therefore allow low saturation, while LAB uses relative
background offsets. Geometry rejects color-only evidence. Thin dividers occupy
less than 10% of some patches, so divider contrast uses 98th–2nd percentiles
rather than a 90th–10th measure that falsely rejected synthetic thin channels.
Short segments use a 15%-of-pad extent floor, with spatially separated horizontal
bands and perpendicular intersections. These are development settings, not
calibrated confidence or universal physical-metal tests.

**Combination:** positive QR only → `qr`; positive chip only → `wire`; both →
ambiguous; neither → unknown. Side/orientation uncertainty is preserved separately
and blocks promotion of unresolved source images. No specific printed-layout ID
or field ROI is selected.

## Evaluation and safeguards

All 15 sources and 194 existing normalized candidates are comparison/development
data, not independent final validation. Count unique source files, not candidates.
Compare old proposals, local A, local B and their combination. Without supplied
owner-confirmed per-image labels, do not report accuracy.

Sensitivity probes cover darkness, warm/cool white balance, blur, a reflection
stripe and reduced resolution on copies of the representative search crops.
They measure consistency, not independent accuracy.

Reusable implementation: `docs/experiments/localized_chip_qr/`. Private masks,
crop-first review page and source-bound records remain in the authorized external
classification-results tree. Owner family corrections export JSON; they do not
activate classifiers or alter existing field ROIs.

No normalization changes, field OCR, Tesseract changes, new dependencies or
second-template field annotation are part of this milestone.
