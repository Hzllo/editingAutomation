#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$(CDPATH= cd -- "$ROOT/.." && pwd)}
ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
SHOWS_ROOT=${VIDEO_SHOWS_ROOT:-$WORKSPACE_ROOT/节目}

[ -f "$ASSET_LIBRARY_ROOT/清单.json" ] || { echo "缺少资产清单: $ASSET_LIBRARY_ROOT/清单.json" >&2; exit 1; }
[ -d "$SHOWS_ROOT" ] || { echo "缺少节目目录: $SHOWS_ROOT" >&2; exit 1; }
[ -x "$ASSET_LIBRARY_ROOT/脚本/.local/ffmpeg" ] || { echo "缺少本地 ffmpeg 工具" >&2; exit 1; }
[ -x "$ASSET_LIBRARY_ROOT/脚本/.local/ffprobe" ] || { echo "缺少本地 ffprobe 工具" >&2; exit 1; }

printf '工作区就绪\n资产库: %s\n节目: %s\n' "$ASSET_LIBRARY_ROOT" "$SHOWS_ROOT"
