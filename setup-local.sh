#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$(CDPATH= cd -- "$ROOT/.." && pwd)}
ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
SHOWS_ROOT=${VIDEO_SHOWS_ROOT:-$WORKSPACE_ROOT/节目}
ANIMATION_ROOT=$ROOT/animation

[ -f "$ASSET_LIBRARY_ROOT/清单.json" ] || { echo "缺少资产清单: $ASSET_LIBRARY_ROOT/清单.json" >&2; exit 1; }
[ -d "$SHOWS_ROOT" ] || { echo "缺少节目目录: $SHOWS_ROOT" >&2; exit 1; }
[ -x "$ASSET_LIBRARY_ROOT/脚本/.local/ffmpeg" ] || { echo "缺少本地 ffmpeg 工具" >&2; exit 1; }
[ -x "$ASSET_LIBRARY_ROOT/脚本/.local/ffprobe" ] || { echo "缺少本地 ffprobe 工具" >&2; exit 1; }

if [ ! -x "$ANIMATION_ROOT/node_modules/.bin/hyperframes" ] || [ ! -f "$ANIMATION_ROOT/node_modules/gsap/dist/gsap.min.js" ]; then
  command -v npm >/dev/null 2>&1 || { echo "缺少 npm，无法按 animation/package-lock.json 准备依赖" >&2; exit 1; }
  [ -f "$ANIMATION_ROOT/package-lock.json" ] || { echo "缺少 animation/package-lock.json" >&2; exit 1; }
  mkdir -p "$ANIMATION_ROOT/.home" "$ANIMATION_ROOT/.tmp" "$ANIMATION_ROOT/.npm"
  (
    cd "$ANIMATION_ROOT"
    HOME="$ANIMATION_ROOT/.home" TMPDIR="$ANIMATION_ROOT/.tmp" npm_config_cache="$ANIMATION_ROOT/.npm" \
      npm ci --ignore-scripts --no-audit --no-fund
  )
fi
[ -x "$ANIMATION_ROOT/node_modules/.bin/hyperframes" ] || { echo "HyperFrames 依赖准备失败" >&2; exit 1; }
[ -f "$ANIMATION_ROOT/node_modules/gsap/dist/gsap.min.js" ] || { echo "GSAP 依赖准备失败" >&2; exit 1; }

printf '工作区就绪\n资产库: %s\n节目: %s\n动画依赖: %s\n' "$ASSET_LIBRARY_ROOT" "$SHOWS_ROOT" "$ANIMATION_ROOT/node_modules"
