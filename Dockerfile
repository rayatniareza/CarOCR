# Dockerfile
FROM python:3.12-slim-bookworm

# Install system dependencies for OpenCV and PaddlePaddle / PaddleOCR (CPU-only offline mode)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    libspatialindex-dev \
    && rm -rf /var/lib/apt/lists/*

# Set environment variables for clean performance/offline mode
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1

WORKDIR /app

# Copy dependency requirements
COPY requirements.txt .

# Install dependencies (CPU only)
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download and cache PaddleOCR models during build time for true 100% offline capability
RUN python3 -c "from paddleocr import PaddleOCR; PaddleOCR(lang='fa')"

# Create temporary debug folder
RUN mkdir -p /tmp/ocr_debug && chmod 777 /tmp/ocr_debug

# Copy the application source code
COPY app/ ./app/

# Expose port
EXPOSE 8000

# Run the FastAPI app via Uvicorn on startup
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
