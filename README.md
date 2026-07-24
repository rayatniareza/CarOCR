# Document AI OCR Microservice

An offline production-ready **Document AI OCR Microservice** designed for extracting structured information from Iranian Vehicle Registration Cards (کارت خودرو) and extensible for future document types.

## Features

- **100% Offline Capability**: Runs entirely within container boundaries using CPU-only versions of PyTorch / PaddlePaddle and PaddleOCR.
- **Configurable Pipeline Stages**: Each pipeline stage (Preprocessing, Card Detection, Perspective Transform, Template Alignment, ROI Extraction, OCR, Parser, Validator, Correction) is fully modular, abstract, and replaceable.
- **Robust Card Detection**: Gracefully handles mobile photographs, perspective distortion, rotation, lighting changes, background noise, and partial shadows with automatic contour & min-area rect fallback logic.
- **Flexible Template Engine**: Defines fields with percentage-relative regions (no absolute pixel coordinates), making the pipeline resilient to image resizing or template swaps.
- **OCR Correction Pipeline**: Utilizes RapidFuzz and custom mapping rules to handle common visual confusions (`0 <-> O`, `1 <-> I`, `5 <-> S`, `8 <-> B`) and Persian/Arabic character normalization.
- **Structured JSON Output**: Standardized Pydantic models ensuring high API reliability.
- **Structured Structured Logging**: Highly detailed logging including durations, metrics, resolution, confidence, but strictly omitting sensitive PII/document contents.
- **Optional DebugMode**: Saves intermediate cropped, deskewed, thresholded, and ROI images for troubleshooting.

---

## Tech Stack

- **Python 3.12+**
- **FastAPI**
- **PaddleOCR**
- **OpenCV**
- **NumPy**
- **Pydantic / Pydantic Settings**
- **RapidFuzz**
- **Docker**

---

## Getting Started

### Local Development

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the FastAPI application:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

3. Open standard OpenAPI docs at `http://localhost:8000/docs`.

### Docker (Offline Deploy)

Run with:
```bash
docker compose up --build
```
This sets up a containerized instance of the service on `http://localhost:8000` mapped with automatic health/readiness checks and persistent debug log folder capability.

---

## API Endpoints

### 1. Root / Health
- **GET `/`**: Index status.
- **GET `/health`**: Returns detailed health metadata.
- **GET `/ready`**: Verifies that the microservice backend components and PaddleOCR models are loaded and ready.

### 2. Vehicle Card Extraction
- **POST `/api/v1/documents/vehicle-card`**
  - **Type**: `multipart/form-data`
  - **Parameters**: `file=image.jpg`
  - **Query parameters**: `debug=true` (saves intermediate visual debugging results to `/tmp/ocr_debug/`)

#### Response JSON Example
```json
{
  "success": true,
  "documentType": "VehicleCard",
  "overallConfidence": 0.94,
  "processingTimeMs": 1640,
  "fields": [
    {
      "name": "VIN",
      "value": "IRAN1234567890ABC",
      "confidence": 0.98,
      "boundingBox": {
        "x": 0,
        "y": 0,
        "width": 300,
        "height": 50
      },
      "warnings": []
    }
  ],
  "rawText": "VIN: IRAN1234567890ABC...",
  "warnings": []
}
```

---

## Testing

Run unit, integration, and end-to-end tests:
```bash
python3 -m pytest -v
```
These tests utilize fully synthetic generator models representing various mock Iranian Vehicle Cards to verify correction, preprocessors, and multi-threaded reliability safely.
