#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "${1:-}" = program ]; then
  shift
  PYTHON_BIN="$ROOT/.local/.venv/bin/python"
  [ -x "$PYTHON_BIN" ] || { echo '请先运行 ./setup-local.sh simple-init' >&2; exit 1; }
  exec "$PYTHON_BIN" -s "$ROOT/scripts/catalog.py" audit --media "$@"
fi
[ "$#" -eq 0 ] || { echo '用法: ./check.sh [program 节目目录 [--version vNN]]' >&2; exit 64; }
exec "$ROOT/build.sh" full-init
