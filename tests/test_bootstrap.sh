#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TEMP_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/video-bootstrap.XXXXXX")
trap 'rm -rf "$TEMP_ROOT"' EXIT HUP INT TERM

VIDEO_WORKSPACE_ROOT="$TEMP_ROOT" \
ASSET_LIBRARY_ROOT="$TEMP_ROOT/外部资产库" \
VIDEO_SHOWS_ROOT="$TEMP_ROOT/节目" \
  "$ROOT/setup-local.sh" clone-only >"$TEMP_ROOT/setup.log" 2>&1

[ -d "$TEMP_ROOT/外部资产库/.local" ]
[ -d "$TEMP_ROOT/外部资产库/生成素材" ]
[ -d "$TEMP_ROOT/节目" ]
grep -q '缺少资产清单' "$TEMP_ROOT/setup.log"
printf 'clone-only 空工作区 bootstrap 自测通过\n'
