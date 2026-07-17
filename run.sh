#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_PYTHON="$ROOT_DIR/.venv/bin/python"

if [ ! -x "$VENV_PYTHON" ]; then
    echo "Project virtual environment not found: $VENV_PYTHON"
    echo "Run this first: python3 -m venv .venv"
    echo "Then run: ./.venv/bin/python -m pip install -r requirements.txt"
    exit 1
fi

exec "$VENV_PYTHON" "$ROOT_DIR/main.py"
