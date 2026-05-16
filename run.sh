#!/usr/bin/env bash
# Launch the yt-dlp wrapper. Works in Git Bash, WSL, or Linux/macOS.
# Usage:  ./run.sh
set -euo pipefail

cd "$(dirname "$(readlink -f "$0" 2>/dev/null || echo "$0")")"

if command -v python >/dev/null 2>&1; then
    PYTHON=python
elif command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v py >/dev/null 2>&1; then
    PYTHON=py
else
    echo "Python not found on PATH. Install Python 3.9+ and re-run." >&2
    exit 1
fi

if [ ! -x "venv/Scripts/python.exe" ] && [ ! -x "venv/bin/python" ]; then
    echo "Creating virtual environment..."
    "$PYTHON" -m venv venv
fi

if [ -x "venv/Scripts/python.exe" ]; then
    VPY="venv/Scripts/python.exe"
else
    VPY="venv/bin/python"
fi

echo "Installing/updating dependencies..."
"$VPY" -m pip install --upgrade pip --quiet --disable-pip-version-check
"$VPY" -m pip install --upgrade -r requirements.txt --quiet --disable-pip-version-check

echo
echo "Starting server at http://127.0.0.1:5000"
echo "(browser opens automatically once the server is ready — Ctrl+C to stop)"
echo

exec "$VPY" app.py
