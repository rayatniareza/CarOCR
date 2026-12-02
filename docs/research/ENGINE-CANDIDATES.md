# OCR Engine Candidates — research baseline

Research checked: 2026-11-29. Re-check official compatibility matrices before implementation because model support changes by release.

## PaddleOCR
Official PaddleOCR documentation lists Persian (`fa`) in the PP-OCRv5 multilingual language set. The current PP-OCRv6 language matrix shown in the official general OCR documentation does not list Persian. Therefore, do not assume PP-OCRv6 is suitable for Persian card text simply because it is newer.

Candidate evaluation:
- PP-OCRv5 Persian model for Persian labels and values
- English/Latin recognition path for VIN, model/type strings and serials
- Compare unified multilingual recognition against script/region-specific routing
- Confirm exact package/model compatibility, deployment license, runtime and hardware requirements

Sources:
- https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html
- https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html

## Tesseract
Use as a baseline only after verifying Persian traineddata quality, version, script direction behavior, and performance on the actual card typography. The project has not yet established a Tesseract benchmark.

Official source:
- https://github.com/tesseract-ocr/tessdata

## Custom recognizer
Consider fine-tuning only if:
- representative data shows baseline errors concentrated in repeatable glyph/field classes
- data rights and annotation quality are sufficient
- model maintenance and deployment cost are acceptable
- held-out evaluation demonstrates meaningful improvement

## Important distinction
Language support in a model card does not guarantee adequate accuracy on this card layout, font, image quality, or identifier types. Benchmark on a representative dataset before selection.
