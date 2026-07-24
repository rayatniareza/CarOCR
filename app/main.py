import time
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from app.api.router import router as document_router
from app.config.config import settings, logger

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Offline Document AI OCR Microservice optimized for Iranian Vehicle Cards with pluggable pipeline layers and template engine.",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# Root Endpoint
@app.get("/", tags=["General"])
async def root():
    return {
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


# Health Endpoint
@app.get("/health", status_code=status.HTTP_200_OK, tags=["Monitoring"])
async def health():
    """
    Returns app health details.
    """
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "offline": True
    }


# Readiness Endpoint
@app.get("/ready", status_code=status.HTTP_200_OK, tags=["Monitoring"])
async def readiness():
    """
    Checks if the backend components and PaddleOCR models are loaded and ready.
    """
    try:
        from app.api.router import pipeline
        # Lazy check or early initialize models on startup
        pipeline.ocr_engine.initialize()
        return {
            "status": "ready",
            "components": {
                "paddle_ocr": "initialized"
            }
        }
    except Exception as e:
        logger.error("Readiness check failed", extra={"error": str(e)})
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "error": str(e)}
        )


# Include document processor router
app.include_router(document_router, prefix="/api")


# Startup event to warm up models
@app.on_event("startup")
async def startup_event():
    logger.info("Starting up Document AI OCR Microservice...")
    try:
        from app.api.router import pipeline
        pipeline.ocr_engine.initialize()
        logger.info("Pre-warmed and loaded OCR models successfully on startup.")
    except Exception as e:
        logger.error("Model pre-warming failed during startup. Lazy load fallback will be used.", extra={"error": str(e)})
