#!/usr/bin/env bash

cd -- "$(dirname -- "$0")" || exit 1
exec uv run --locked --no-dev uvicorn app:app --app-dir src --port 8080 "$@"
