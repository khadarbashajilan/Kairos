# The whole app in one image: nginx serves the client and proxies /api to the API.
# PostgreSQL is not included. Build from the project root: docker build -t kairos .

FROM node:24-alpine AS client
WORKDIR /app
COPY client/package.json client/package-lock.json ./
RUN npm ci
COPY client/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.12.23 AS uv

FROM python:3.13-slim-bookworm AS dependencies
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
COPY server/pyproject.toml server/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

FROM python:3.13-slim-bookworm
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx-light \
    && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default

COPY --from=dependencies /app/.venv .venv
COPY server/alembic.ini ./
COPY server/migrations/ migrations/
COPY server/src/ src/
COPY --from=client /app/dist /usr/share/nginx/html
COPY client/nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/start.sh ./

# The API shares this container, and nginx runs without root.
RUN sed -i 's#http://api:8080#http://127.0.0.1:8000#' /etc/nginx/conf.d/default.conf \
    && sed -i 's#^pid .*#pid /tmp/nginx.pid;#; /^user /d' /etc/nginx/nginx.conf \
    && ln -sf /dev/stdout /var/log/nginx/access.log \
    && ln -sf /dev/stderr /var/log/nginx/error.log \
    && chown -R 10001:10001 /var/lib/nginx \
    && chmod -R a+rX alembic.ini migrations src start.sh /usr/share/nginx/html /etc/nginx

USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=2s \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=2).close(); urlopen('http://127.0.0.1:8080/', timeout=2).close()"]
CMD ["bash", "start.sh"]
