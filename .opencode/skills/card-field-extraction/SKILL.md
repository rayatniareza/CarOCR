---
name: Card Field Extraction
description: Extracts and specifies fields from Iranian vehicle-card samples without guessing unreadable values.
---
# Card Field Extraction

1. Identify card side and visible label before assigning a value.
2. Record field key, Persian label, side, raw OCR text, normalized candidate, confidence, bounding box, and validation outcomes.
3. Preserve Persian and Latin representations. Normalize digits only into a separate canonical value.
4. Do not normalize ambiguous characters in VIN or serial identifiers without retaining the raw string.
5. Mark unreadable, absent, occluded, and not-applicable as distinct states.
6. Never infer owner name, national identifier, VIN, plate, engine number, chassis number, or serial number.
7. Keep the plate as structured components and also preserve the displayed composite string.
8. For paired cards, compare repeated VIN/chassis values but report mismatch rather than overwriting either side.
9. Treat sample-specific label/value placement as a template hypothesis, not a universal standard.
