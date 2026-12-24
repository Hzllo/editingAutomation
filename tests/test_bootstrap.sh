#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TEMP_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/video-bootstrap.XXXXXX")
trap 'rm -rf "$TEMP_ROOT"' EXIT HUP INT TERM

VIDEO_WORKSPACE_ROOT="$TEMP_ROOT" \
ASSET_LIBRARY_ROOT="$TEMP_ROOT/外部资产库" \
VIDEO_SHOWS_ROOT="$TEMP_ROOT/节目" \
  "$ROOT/setup-local.sh" simple-init >"$TEMP_ROOT/setup.log" 2>&1

[ -d "$TEMP_ROOT/外部资产库/.local" ]
[ -d "$TEMP_ROOT/外部资产库/生成素材" ]
[ -d "$TEMP_ROOT/节目" ]
grep -q '缺少资产清单' "$TEMP_ROOT/setup.log"
[ -x "$ROOT/scripts/audio/f5-tts.sh" ]
[ -f "$ROOT/.agents/skills/blender-cli/SKILL.md" ]
grep -q 'ASSET_LIBRARY_ROOT/.local' "$ROOT/setup-local.sh"
grep -q 'BLENDER_BIN' "$ROOT/setup-local.sh"

if VIDEO_WORKSPACE_ROOT="$ROOT" \
  ASSET_LIBRARY_ROOT="$ROOT/资产库-错误位置" \
  VIDEO_SHOWS_ROOT="$ROOT/节目-错误位置" \
  "$ROOT/setup-local.sh" simple-init >"$TEMP_ROOT/inside-repo.log" 2>&1; then
  echo 'setup-local.sh 应拒绝仓库内的外部目录' >&2
  exit 1
fi
grep -q '外部工作区不能位于自动化仓库内' "$TEMP_ROOT/inside-repo.log"

printf 'simple-init 空工作区 bootstrap 自测通过\n'
