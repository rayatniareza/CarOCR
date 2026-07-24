import uuid
from fastapi import APIRouter, UploadFile, File, Query, HTTPException, status
from app.models.response_models import OcrResponse
from app.pipeline.ocr_pipeline import DocumentOcrPipeline
from app.config.config import logger

router = APIRouter(prefix="/v1/documents", tags=["documents"])
pipeline = DocumentOcrPipeline()


@router.post(
    "/vehicle-card",
    response_model=OcrResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract structured data from an Iranian Vehicle Registration Card",
    description="Accepts an image file of an Iranian Vehicle Registration Card, applies preprocessing, deskews, cuts ROIs, and performs offline PaddleOCR per field."
)
async def process_vehicle_card(
    file: UploadFile = File(..., description="Image file (JPG/PNG/WEBP/etc)"),
    debug: bool = Query(False, description="Enable saving of intermediate pipeline visualization images for debugging")
):
    # Log incoming request details (excluding sensitive details)
    request_id = str(uuid.uuid4())
    logger.info(
        "Received vehicle card upload request.",
        extra={
            "request_id": request_id,
            "filename": file.filename,
            "content_type": file.content_type,
            "debug_mode": debug
        }
    )

    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        logger.error(
            "Uploaded file is not a valid image.",
            extra={"request_id": request_id, "content_type": file.content_type}
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Please upload an image."
        )

    try:
        image_bytes = await file.read()

        # Run OCR Pipeline
        result = pipeline.process_image(
            image_bytes=image_bytes,
            document_type="VehicleCard",
            debug=debug,
            request_id=request_id
        )

        return result

    except ValueError as val_err:
        logger.error(
            "Image loading / decoding error",
            extra={"request_id": request_id, "error": str(val_err)}
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(val_err)
        )
    except Exception as e:
        logger.error(
            "Unexpected error occurred in OCR pipeline",
            extra={"request_id": request_id, "error": str(e)}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OCR pipeline failed: {str(e)}"
        )
