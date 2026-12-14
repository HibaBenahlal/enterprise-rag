FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# System deps kept minimal (psycopg is binary; PyMuPDF wheels are self-contained)
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# CPU-only torch first: the target machines have no GPU, and the default
# Linux wheel would pull several GB of CUDA/NVIDIA packages.
RUN pip install --upgrade pip \
    && pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.0,<3" \
    && pip install -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini

RUN mkdir -p data/uploads data/chromadb /root/.cache

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
    CMD curl -sf http://localhost:8000/health || exit 1

# Migrations first (idempotent), then serve. create_all in the app lifespan
# is a safety net for fresh SQLite dev databases.
CMD ["sh", "-c", "alembic upgrade head || echo '[warn] alembic upgrade failed, relying on create_all'; uvicorn app.main:app --host 0.0.0.0 --port 8000"]
