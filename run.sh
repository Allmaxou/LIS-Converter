#!/usr/bin/env bash
# Usage : ./run.sh [hote] [port]   (hote 0.0.0.0 pour ouvrir au reseau interne)
cd "$(dirname "$0")/backend" || exit 1
exec python -m uvicorn app.main:app --host "${1:-127.0.0.1}" --port "${2:-8000}"
