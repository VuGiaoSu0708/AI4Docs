FROM nvidia/cuda:12.6.3-cudnn-runtime-ubuntu22.04

WORKDIR /app

# Prevent interactive prompts during apt
ENV DEBIAN_FRONTEND=noninteractive

# Install Python 3.11, pip, and system dependencies
RUN apt-get update && apt-get install -y \
    software-properties-common \
    gcc \
    curl \
    libpq-dev \
    poppler-utils \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && add-apt-repository -y ppa:deadsnakes/ppa \
    && apt-get update && apt-get install -y \
    python3.11 \
    python3.11-dev \
    python3.11-distutils \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Ensure python3.11 is the default python3
RUN update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 \
    && update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1

# Upgrade pip
RUN python -m pip install --upgrade pip setuptools wheel

# Download Tesseract language data (Vietnamese + English)
RUN mkdir -p /usr/share/tesseract-ocr/4.00/tessdata && \
    curl -L -o /usr/share/tesseract-ocr/4.00/tessdata/vie.traineddata \
        https://github.com/tesseract-ocr/tessdata/raw/main/vie.traineddata && \
    curl -L -o /usr/share/tesseract-ocr/4.00/tessdata/eng.traineddata \
        https://github.com/tesseract-ocr/tessdata/raw/main/eng.traineddata || true

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download RapidOCR models (lightweight)
RUN python -c "from rapidocr_onnxruntime import RapidOCR; RapidOCR()" || true

# Pre-download marker models (GPU-accelerated; downloads on first use if skipped)
# NOTE: Uncomment after initial setup if you want models baked into the image
# RUN python -c "from marker.models import create_model_dict; create_model_dict()" || true

# Copy application code
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Create storage directories
RUN mkdir -p /app/storage/documents /app/storage/crawls /app/storage/exports /app/storage/temp

ENV PYTHONPATH=/app
ENV STORAGE_PATH=/app/storage
# Tell NVIDIA Container Toolkit to expose all GPUs
ENV NVIDIA_VISIBLE_DEVICES=all
ENV NVIDIA_DRIVER_CAPABILITIES=compute,utility

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
