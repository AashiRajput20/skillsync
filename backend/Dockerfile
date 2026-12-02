FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/models \
    SKILLSYNC_DB_PATH=/data/skillsync.db

# Non-root user. /data and /models are created here so the named volumes inherit this ownership.
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /data /models /app/docs \
    && chown -R app:app /data /models /app

WORKDIR /app

COPY requirements-backend.txt .
# CPU-only PyTorch first (much smaller), then everything else.
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements-backend.txt

COPY --chown=app:app backend/app /app/backend/app
COPY --chown=app:app backend/scripts /app/backend/scripts

WORKDIR /app/backend
USER app
EXPOSE 8000

# 1. seed jobs only if the table is empty  2. build embeddings (a failure must not stop the API;
# the app falls back to keyword search)  3. start the server
CMD ["sh", "-c", "python -m scripts.seed_jobs && (python -m scripts.build_embeddings || echo 'WARNING: embeddings not built, using keyword fallback') && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]