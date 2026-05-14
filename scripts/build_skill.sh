#!/usr/bin/env bash
set -euo pipefail

VERSION=$(grep '^version' pyproject.toml | head -1 | sed 's/.*"\(.*\)"/\1/')
ZIP_FILE="dist/sarna-battletech-skill.zip"

mkdir -p dist
rm -f "$ZIP_FILE"

# Zip with sarna-battletech/ prefix so it extracts correctly
cd skills
zip -r "../$ZIP_FILE" sarna-battletech/ -x '*.DS_Store' -x '__pycache__/*'
cd ..

echo "Built $ZIP_FILE (v$VERSION, $(du -h "$ZIP_FILE" | cut -f1))"
