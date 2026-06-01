# ── Stage 1: Builder (optional multi-stage bonus) ─────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: Runtime ──────────────────────────────────────────────────────────
FROM python:3.12-slim

WORKDIR /app

# Runtime dependencies for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy project source
COPY . .

# Copy entrypoint script and set permissions (must be done before USER switch)
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Don't run as root
RUN useradd --no-create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

# Entrypoint handles: migrate → superuser → gunicorn
ENTRYPOINT ["/entrypoint.sh"]
