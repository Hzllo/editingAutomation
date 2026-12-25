#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
MODE=${1:-simple-init}
"$ROOT/setup-local.sh" "$MODE"

cd "$ROOT"
export UV_CACHE_DIR="$ROOT/.local/uv-cache" PYTHONNOUSERSITE=1
PYTHON_BIN="$ROOT/.local/.venv/bin/python"
"$PYTHON_BIN" -m py_compile scripts/*.py scripts/audio/*.py tests/*.py animation/*.py
for script in setup-local.sh check.sh build.sh verify.sh animation/*.sh tests/*.sh; do
  sh -n "$script"
done
tests/test_bootstrap.sh
if [ "$MODE" = full-init ]; then
  "$PYTHON_BIN" scripts/catalog.py check
fi
PYTHONPATH="$ROOT/scripts" "$PYTHON_BIN" -m unittest discover -s tests -v
printf '代码构建通过 (%s)\n' "$MODE"
