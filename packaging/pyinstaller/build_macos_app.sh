#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
DIST_DIR="$ROOT_DIR/packaging/dist/macos-app"
BUILD_DIR="$ROOT_DIR/packaging/build/macos-app"
SPEC_FILE="$ROOT_DIR/packaging/pyinstaller/YouLoad-macos-app.spec"
PYINSTALLER_PYTHON="$ROOT_DIR/.venv/bin/python"

if [ ! -x "$PYINSTALLER_PYTHON" ]; then
    echo "Project virtual environment not found: $PYINSTALLER_PYTHON"
    echo "Run this first: python3 -m venv .venv"
    echo "Then run: ./.venv/bin/python -m pip install -r requirements.txt"
    exit 1
fi

mkdir -p "$DIST_DIR" "$BUILD_DIR"

cd "$ROOT_DIR"
"$PYINSTALLER_PYTHON" -m PyInstaller     --noconfirm     --clean     --distpath "$DIST_DIR"     --workpath "$BUILD_DIR"     "$SPEC_FILE"

echo "Built macOS app bundle at: $DIST_DIR/YouLoad.app"
