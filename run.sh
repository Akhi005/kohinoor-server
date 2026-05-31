#!/usr/bin/env bash
# Launch Kohinoor. No dependencies — pure Python 3 standard library.
cd "$(dirname "$0")" || exit 1
PORT=$(python3 -c "import json;print(json.load(open('data/config.json'))['server']['port'])")
URL="http://127.0.0.1:${PORT}"
echo "Starting Kohinoor on ${URL}"
# Open the browser shortly after the server boots (non-blocking).
( sleep 1.5; (xdg-open "$URL" >/dev/null 2>&1 || true) ) &
exec python3 app.py
