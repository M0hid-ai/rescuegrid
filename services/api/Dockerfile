# RescueGrid by InitialCommitSiri — FastAPI backend for Cloud Run.
# Build context = repository root (needs shared/, geo/exports/, demo/):
#   docker build -f services/api/Dockerfile -t rescuegrid-api .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    RESCUEGRID_ROOT=/app \
    DEMO_CACHE=1 \
    PORT=8080

WORKDIR /app/services/api

COPY services/api/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY shared /app/shared
COPY geo/exports /app/geo/exports
COPY demo /app/demo
COPY services/api/app ./app

RUN useradd --create-home --uid 10001 rescuegrid && mkdir -p /app/services/api/.cache && chown -R rescuegrid /app/services/api/.cache
USER rescuegrid

EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers"]
