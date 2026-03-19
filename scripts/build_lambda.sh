#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="dist/lambda-package"
ZIP_FILE="dist/lambda.zip"

# Clean previous build
rm -rf "$DIST_DIR" "$ZIP_FILE"
mkdir -p "$DIST_DIR"

# Install the project + dependencies into the package directory
# Try cross-platform first (for building on macOS targeting Lambda Linux),
# fall back to plain install (works on Linux / CI).
pip install . \
  --target "$DIST_DIR" \
  --platform manylinux2014_x86_64 \
  --only-binary=:all: \
  --python-version 3.13 \
  2>/dev/null || \
pip install . --target "$DIST_DIR"

# Verify the handler module is in place
if [ ! -f "$DIST_DIR/sarna_mcp/lambda_handler.py" ]; then
  echo "ERROR: lambda_handler.py not found in package" >&2
  exit 1
fi

# Create the zip
cd "$DIST_DIR"
zip -r "../../$ZIP_FILE" . -x '*.pyc' '__pycache__/*' '*.dist-info/*'
cd ../..

echo "Built $ZIP_FILE ($(du -h "$ZIP_FILE" | cut -f1))"
