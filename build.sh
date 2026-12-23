#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
MODE=${1:-clone-only}
case "$MODE" in
  clone-only)
    "$ROOT/setup-local.sh" clone-only
    ;;
  --full|full-workspace)
    "$ROOT/setup-local.sh" full-workspace
    ;;
  *)
    echo "用法: $0 [clone-only|--full]" >&2
    exit 64
    ;;
esac

cd "$ROOT"
export UV_CACHE_DIR="$ROOT/.local/uv-cache" PYTHONNOUSERSITE=1
PYTHON_BIN="$ROOT/.local/.venv/bin/python"
"$PYTHON_BIN" -m py_compile scripts/*.py scripts/audio/*.py tests/*.py animation/*.py
sh -n setup-local.sh check.sh build.sh verify.sh animation/*.sh
tests/test_bootstrap.sh
PYTHONPATH="$ROOT/scripts" "$PYTHON_BIN" -m unittest -v tests/test_catalog.py tests/test_local_env.py
if [ "$MODE" != clone-only ]; then
  "$ROOT/check.sh"
fi
printf '代码构建通过 (%s)\n' "$MODE"
