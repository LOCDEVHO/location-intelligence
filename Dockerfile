# ==============================================================================
# Stage 1: Build Frontend React + Vite + TypeScript + Tailwind CSS v4
# ==============================================================================
FROM node:22-alpine AS frontend-builder

WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build


# ==============================================================================
# Stage 2: Production Backend (Django 5.2 + WhiteNoise + Gunicorn)
# ==============================================================================
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/backend/requirements.txt

COPY backend/ /app/backend/
COPY scripts/ /app/scripts/
COPY --from=frontend-builder /app/frontend/dist/ /app/frontend/dist/

RUN mkdir -p /app/backend/data /app/backend/staticfiles

WORKDIR /app/backend

RUN SECRET_KEY=build-only-secret-key DEBUG=False python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --database=default --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 3 --timeout 250 --graceful-timeout 250 --access-logfile - --error-logfile -"]
