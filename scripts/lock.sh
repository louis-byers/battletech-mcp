#!/usr/bin/env bash
set -euo pipefail

# Regenerate requirements.lock and requirements-dev.lock from pyproject.toml.
# Pass-through args support common flows:
#   bash scripts/lock.sh                          # refresh (no version bumps)
#   bash scripts/lock.sh --upgrade                # upgrade everything
#   bash scripts/lock.sh --upgrade-package httpx  # upgrade one package

pip-compile pyproject.toml -o requirements.lock "$@"
pip-compile pyproject.toml --extra dev -o requirements-dev.lock "$@"
