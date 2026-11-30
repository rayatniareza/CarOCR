---
name: OCR Evaluation
description: Plans reproducible OCR engine comparisons and field-level accuracy evaluation.
---
# OCR Evaluation

- Freeze dataset version, annotation guide, model version, preprocessing version, and evaluation code version.
- Split by physical card/vehicle identity before augmentation to prevent leakage.
- Report metrics per field and per capture condition; aggregate accuracy can hide catastrophic VIN/plate errors.
- Use exact match for identifiers and categorical fields; report CER/WER for free text where useful.
- Report coverage/abstention rate alongside accuracy.
- Calibrate confidence on held-out data; raw engine confidence is not automatically a probability.
- Evaluate front-only, back-only, and paired-card scenarios separately.
- Include confidence intervals and sample counts.
- Never tune thresholds on the final test set.
