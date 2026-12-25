#!/usr/bin/env bash
# Migrate, then run the API and nginx. If either one stops, stop the container.
set -e

alembic upgrade head

uvicorn app:app --host 127.0.0.1 --port 8000 &
nginx -g 'daemon off;' &

trap 'kill $(jobs -p) 2>/dev/null' TERM INT
status=0
wait -n || status=$?
kill $(jobs -p) 2>/dev/null || true
wait || true
exit "$status"
