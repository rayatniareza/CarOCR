---
name: Image Quality
description: Specifies image quality checks and preprocessing for mobile photographs of vehicle cards.
---
# Image Quality

Check orientation, dimensions, blur, glare, shadows, exposure, perspective, crop, occlusion, compression artifacts, and card boundary visibility.

Return actionable recapture reasons. Preserve the original image and record every transformation. Avoid aggressive denoising, sharpening, thresholding, or resizing that erases thin strokes and Persian dots. Compare raw and processed crops. Keep front/back side classification independent from OCR success.
