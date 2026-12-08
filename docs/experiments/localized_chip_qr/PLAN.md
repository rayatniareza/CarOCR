# Localized chip versus QR development experiment

The owner's "wire" means a visible SIM-like **metallic contact chip**, not a
thread, antenna or decorative line. Keep canonical family ID `wire`, display
"Chip / wire-type", and keep family identification separate from printed layout.

Pre-execution criteria:

- Derive one shared classification search rectangle from representative existing
  chip/QR locations; persist measurements/provenance independently of field ROIs.
- A: local OpenCV QR geometry plus finder-pattern/contrast/texture evidence;
  grayscale, scale and threshold variants, without decode calls.
- B: local HSV/LAB metallic-color components plus size/shape and internal contact
  dividing lines. Neither QR absence nor a yellow rectangle alone is sufficient.
- Combine positive evidence; both → ambiguous, neither → unknown. Record side
  and orientation uncertainty separately; do not infer a precise printed layout.
- Use all 15 existing source identities and existing normalized candidates.
  Keep no-candidate failures separate; never count candidates as independent cards.
- Compare against previous source classifications. No owner-confirmed per-image
  label file was supplied, so do not report accuracy.
- Synthetic positives/distractors/conflicts, candidate disagreement, crop-coordinate
  mapping and real-artifact integrity checks precede owner handoff.
- Sensitivity to lighting, white balance, blur, reflections and resolution is
  measured with derived copies only; not independent final validation.
- Browser test on synthetic review data; primary real view emphasizes enlarged
  search crops, QR/chip overlays and segmentation masks. Export owner labels.
- No normalization, OCR, existing ROI edits, operational activation, downloads,
  new packages, external processing, commits or pushes.
