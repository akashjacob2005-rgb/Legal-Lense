# syntax=docker/dockerfile:1

# ---- Stage 1: build the React app -------------------------------------------
FROM node:22-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Python API + built frontend, one container, one origin ----------
FROM python:3.12-slim AS runtime

# Tesseract for OCR, plus the libraries PDF rendering needs.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Set WITH_ML=true to add LegalBERT, DocTR and PaddleOCR (much larger image).
ARG WITH_ML=false
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    FRONTEND_DIST=/app/frontend/dist DATABASE_PATH=/app/data/legal_lense.db
WORKDIR /app/backend
COPY backend/requirements*.txt ./
RUN pip install -r requirements.txt \
    && if [ "$WITH_ML" = "true" ]; then pip install -r requirements-ml.txt; fi

COPY backend/ ./
COPY --from=frontend /build/dist /app/frontend/dist
RUN useradd --create-home app && mkdir -p /app/data && chown -R app /app/data
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"
CMD ["uvicorn", "legal_lense.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
