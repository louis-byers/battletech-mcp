#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="dist/lambda-package"
ZIP_FILE="dist/lambda.zip"

# Clean previous build
rm -rf "$DIST_DIR" "$ZIP_FILE"
mkdir -p "$DIST_DIR"

# 1) Install pinned dependencies from the lock file.
# Try cross-platform first (for building on macOS targeting Lambda arm64),
# fall back to plain install (works on Linux / CI).
pip install -r requirements.lock \
  --target "$DIST_DIR" \
  --platform manylinux2014_aarch64 \
  --only-binary=:all: \
  --python-version 3.13 \
  2>/dev/null || \
pip install -r requirements.lock --target "$DIST_DIR"

# 2) Install the project itself without re-resolving deps — the lock is authoritative.
pip install . --target "$DIST_DIR" --no-deps

# Verify the handler module is in place
if [ ! -f "$DIST_DIR/sarna_mcp/lambda_handler.py" ]; then
  echo "ERROR: lambda_handler.py not found in package" >&2
  exit 1
fi

# Create the zip
cd "$DIST_DIR"
zip -r "../../$ZIP_FILE" . -x '*.pyc' -x '__pycache__/*'
cd ../..

echo "Built $ZIP_FILE ($(du -h "$ZIP_FILE" | cut -f1))"
