#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=$(CDPATH= cd -- "$ROOT/.." && pwd)
export VIDEO_WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$WORKSPACE_ROOT}
export ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
export VIDEO_SHOWS_ROOT=${VIDEO_SHOWS_ROOT:-$WORKSPACE_ROOT/节目}

cd "$ROOT"
"$ROOT/setup-local.sh" full-workspace
python3 scripts/catalog.py check
PYTHONPATH="$ROOT/scripts" python3 -m unittest -v tests/test_catalog.py
python3 -m py_compile scripts/*.py scripts/audio/*.py tests/*.py animation/*.py
printf '脚本语法和资产单测通过\n'
