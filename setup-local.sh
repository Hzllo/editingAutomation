#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$(CDPATH= cd -- "$ROOT/.." && pwd)}
ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
SHOWS_ROOT=${VIDEO_SHOWS_ROOT:-$WORKSPACE_ROOT/节目}
ANIMATION_ROOT=$ROOT/animation
LOCAL_TOOLS_ROOT=${VIDEO_LOCAL_TOOLS:-$ASSET_LIBRARY_ROOT/脚本/.local}
WHISPER_MODEL=${WHISPER_MODEL_PATH:-$LOCAL_TOOLS_ROOT/ggml-small-q5_1.bin}
MODE=${1:-clone-only}

case "$MODE" in
  clone-only|full-workspace) ;;
  *)
    echo "用法: $0 [clone-only|full-workspace]" >&2
    exit 64
    ;;
esac

mkdir -p "$ASSET_LIBRARY_ROOT" "$ASSET_LIBRARY_ROOT/.local" \
  "$ASSET_LIBRARY_ROOT/生成素材" "$ASSET_LIBRARY_ROOT/音频" \
  "$ASSET_LIBRARY_ROOT/参考" "$ASSET_LIBRARY_ROOT/模板" "$ASSET_LIBRARY_ROOT/脚本" \
  "$SHOWS_ROOT"

missing=0
missing_items=''
note_missing() {
  missing=$((missing + 1))
  missing_items="$missing_items\n  - $1\n    搜索路径: $2\n    下一步: $3"
}
tool_available() {
  [ -x "$LOCAL_TOOLS_ROOT/$1" ] || command -v "$1" >/dev/null 2>&1
}

if [ ! -f "$ANIMATION_ROOT/package-lock.json" ]; then
  note_missing "animation/package-lock.json" "$ANIMATION_ROOT" \
    "从完整仓库重新克隆，或恢复 animation/package-lock.json"
else
  if [ ! -x "$ANIMATION_ROOT/node_modules/.bin/hyperframes" ] || \
     [ ! -f "$ANIMATION_ROOT/node_modules/gsap/dist/gsap.min.js" ]; then
    if command -v npm >/dev/null 2>&1; then
      mkdir -p "$ANIMATION_ROOT/.home" "$ANIMATION_ROOT/.tmp" "$ANIMATION_ROOT/.npm"
      echo "准备动画依赖: npm ci --ignore-scripts --no-audit --no-fund"
      (
        cd "$ANIMATION_ROOT"
        HOME="$ANIMATION_ROOT/.home" TMPDIR="$ANIMATION_ROOT/.tmp" \
          npm_config_cache="$ANIMATION_ROOT/.npm" \
          npm ci --ignore-scripts --no-audit --no-fund
      ) || note_missing "animation/node_modules" "$ANIMATION_ROOT/package-lock.json" \
        "检查 npm 网络或缓存后重试: (cd animation && npm ci --ignore-scripts --no-audit --no-fund)"
    else
      note_missing "npm" "$PATH" "安装 Node.js/npm 后重试: $0 $MODE"
    fi
  fi
  [ -x "$ANIMATION_ROOT/node_modules/.bin/hyperframes" ] || \
    note_missing "HyperFrames" "$ANIMATION_ROOT/node_modules/.bin/hyperframes" \
      "运行: (cd animation && npm ci --ignore-scripts --no-audit --no-fund)"
  [ -f "$ANIMATION_ROOT/node_modules/gsap/dist/gsap.min.js" ] || \
    note_missing "GSAP" "$ANIMATION_ROOT/node_modules/gsap/dist/gsap.min.js" \
      "运行: (cd animation && npm ci --ignore-scripts --no-audit --no-fund)"
fi

PYTHON_BIN=${PYTHON_BIN:-python3}
PYTHON_USER_SITE=${VIDEO_PYTHON_USER_SITE:-}
if [ -z "$PYTHON_USER_SITE" ] && command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_USER_SITE=$($PYTHON_BIN -m site --user-site 2>/dev/null || true)
fi
PYTHON_PATHS="$PYTHON_USER_SITE:$ROOT/.python:$ASSET_LIBRARY_ROOT/.local/python:$ASSET_LIBRARY_ROOT/音频/人声预设/v01/.local/python"
PYTHON_OK=0
OLD_PYTHONPATH=${PYTHONPATH:-}
for candidate in $(printf '%s' "$PYTHON_PATHS" | tr ':' ' '); do
  [ -d "$candidate" ] || continue
  if PYTHONPATH="$candidate${OLD_PYTHONPATH:+:$OLD_PYTHONPATH}" "$PYTHON_BIN" -c 'import PIL' >/dev/null 2>&1; then
    PYTHON_OK=1
    echo "Pillow 可用路径: $candidate"
    break
  fi
done
if [ "$PYTHON_OK" -eq 0 ]; then
  note_missing "Python Pillow" "$PYTHON_PATHS" \
    "安装到本地路径: $PYTHON_BIN -m pip install --target '$ROOT/.python' -r '$ROOT/runtime/python-requirements.txt'"
fi

if [ "$MODE" = clone-only ]; then
  [ -f "$ASSET_LIBRARY_ROOT/清单.json" ] || \
    echo "提示: 缺少资产清单 $ASSET_LIBRARY_ROOT/清单.json；接入外部资产库后运行: $0 full-workspace" >&2
  tool_available ffmpeg || \
    echo "提示: 缺少 FFmpeg，搜索 $LOCAL_TOOLS_ROOT/ffmpeg 和 PATH；完整验收前请接入本地工具" >&2
  tool_available ffprobe || \
    echo "提示: 缺少 ffprobe，搜索 $LOCAL_TOOLS_ROOT/ffprobe 和 PATH；完整验收前请接入本地工具" >&2
  tool_available whisper-cli || \
    echo "提示: 缺少 whisper-cli，搜索 $LOCAL_TOOLS_ROOT/whisper-cli 和 PATH；完整验收前请接入本地工具" >&2
  [ -s "$WHISPER_MODEL" ] || \
    echo "提示: 缺少 whisper 模型，搜索 ${WHISPER_MODEL}；不要在 bootstrap 中生成生产资产" >&2
fi

if [ "$MODE" = full-workspace ]; then
  [ -f "$ASSET_LIBRARY_ROOT/清单.json" ] || \
    note_missing "资产清单 清单.json" "$ASSET_LIBRARY_ROOT" \
      "接入已登记的外部资产库后设置 ASSET_LIBRARY_ROOT，再运行: $0 full-workspace"
  tool_available ffmpeg || \
    note_missing "FFmpeg" "$LOCAL_TOOLS_ROOT/ffmpeg; PATH" \
      "接入包含本地 FFmpeg 的资产库，或设置 VIDEO_LOCAL_TOOLS"
  tool_available ffprobe || \
    note_missing "ffprobe" "$LOCAL_TOOLS_ROOT/ffprobe; PATH" \
      "接入包含本地 ffprobe 的资产库，或设置 VIDEO_LOCAL_TOOLS"
  tool_available whisper-cli || \
    note_missing "whisper-cli" "$LOCAL_TOOLS_ROOT/whisper-cli; PATH" \
      "接入包含 whisper.cpp 的资产库，或设置 VIDEO_LOCAL_TOOLS"
  [ -s "$WHISPER_MODEL" ] || \
    note_missing "whisper 模型 ggml-small-q5_1.bin" "$WHISPER_MODEL" \
      "接入已登记模型后重试，不要在 bootstrap 中自动生成生产资产"
fi

if [ "$missing" -gt 0 ]; then
  printf '初始化存在 %s 个缺项:%b\n' "$missing" "$missing_items" >&2
  if [ "$MODE" = clone-only ]; then
    echo 'clone-only 已创建目录并保留可继续构建的代码环境；接入资产后运行 full-workspace。' >&2
    exit 0
  fi
  echo 'full-workspace 未完成，退出码 2；先按上面的下一步命令补齐缺项。' >&2
  exit 2
fi

printf '本地初始化完成 (%s)\n工作区: %s\n资产库: %s\n节目: %s\n动画依赖: %s\n' \
  "$MODE" "$WORKSPACE_ROOT" "$ASSET_LIBRARY_ROOT" "$SHOWS_ROOT" "$ANIMATION_ROOT/node_modules"
