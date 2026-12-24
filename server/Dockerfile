FROM postgres:17 AS database

HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=2s \
    CMD pg_isready -q -h 127.0.0.1 -t 2 -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-${POSTGRES_USER:-postgres}}"

FROM ghcr.io/astral-sh/uv:0.12.23 AS uv

FROM python:3.13-slim-bookworm AS dependencies
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

FROM python:3.13-slim-bookworm AS api
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY --from=dependencies /app/.venv .venv
COPY alembic.ini ./
COPY migrations/ migrations/
COPY src/ src/
RUN chmod -R a+rX alembic.ini migrations src

USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=2s \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/health', timeout=2).close()"]
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
