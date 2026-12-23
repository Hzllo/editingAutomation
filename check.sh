#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=$(CDPATH= cd -- "$ROOT/.." && pwd)
export VIDEO_WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$WORKSPACE_ROOT}
export ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
export VIDEO_SHOWS_ROOT=${VIDEO_SHOWS_ROOT:-$WORKSPACE_ROOT/节目}
export UV_CACHE_DIR="$ROOT/.local/uv-cache" PYTHONNOUSERSITE=1
PYTHON_BIN="$ROOT/.local/.venv/bin/python"

cd "$ROOT"
"$ROOT/setup-local.sh" full-workspace
"$PYTHON_BIN" scripts/catalog.py check
PYTHONPATH="$ROOT/scripts" "$PYTHON_BIN" -m unittest -v tests/test_catalog.py tests/test_local_env.py
"$PYTHON_BIN" -m py_compile scripts/*.py scripts/audio/*.py tests/*.py animation/*.py
printf '脚本语法和资产单测通过\n'
