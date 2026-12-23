#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$(CDPATH= cd -- "$ROOT/.." && pwd)}
LOCAL_ROOT=$ROOT/.local
VENV=$LOCAL_ROOT/.venv
UV_CACHE_DIR=$LOCAL_ROOT/uv-cache
export UV_CACHE_DIR PYTHONNOUSERSITE=1
ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
SHOWS_ROOT=${VIDEO_SHOWS_ROOT:-$WORKSPACE_ROOT/节目}
ANIMATION_ROOT=$ROOT/animation
LOCAL_TOOLS_ROOT=${VIDEO_LOCAL_TOOLS:-$ASSET_LIBRARY_ROOT/脚本/.local}
WHISPER_MODEL=${WHISPER_MODEL_PATH:-$LOCAL_TOOLS_ROOT/ggml-small-q5_1.bin}
VOICE_PRESET_ROOT=${VOICE_PRESET_ROOT:-$ASSET_LIBRARY_ROOT/音频/人声预设/v01}
VOICE_LOCAL_ROOT=$VOICE_PRESET_ROOT/.local
VOICE_PYTHON=$VOICE_LOCAL_ROOT/python
F5_TTS_VERSION=${F5_TTS_VERSION:-1.2.0}
MODE=${1:-clone-only}

path_inside_repo() {
  case "$1" in
    "$ROOT"|"$ROOT"/*) return 0 ;;
    *) return 1 ;;
  esac
}

for external_path in "$WORKSPACE_ROOT" "$ASSET_LIBRARY_ROOT" "$SHOWS_ROOT"; do
  if path_inside_repo "$external_path"; then
    echo "外部工作区不能位于自动化仓库内: $external_path" >&2
    exit 64
  fi
done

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
  "$ASSET_LIBRARY_ROOT/音频/人声预设" "$VOICE_LOCAL_ROOT" "$SHOWS_ROOT"

command -v uv >/dev/null 2>&1 || {
  echo '缺少 uv，请先安装 uv；不会回退到系统 Python' >&2
  exit 127
}
mkdir -p "$LOCAL_ROOT" "$UV_CACHE_DIR"
UV_PROJECT_ENVIRONMENT="$VENV" UV_CACHE_DIR="$UV_CACHE_DIR" \
  uv sync --project "$ROOT" --python "${VIDEO_PYTHON_VERSION:-3.12}" --no-dev
PYTHON_BIN=$VENV/bin/python
[ -x "$PYTHON_BIN" ] || { echo "uv 未创建项目解释器: $PYTHON_BIN" >&2; exit 1; }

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

"$PYTHON_BIN" -c 'import PIL' >/dev/null 2>&1 || {
  note_missing "项目虚拟环境中的 Pillow" "$VENV" \
    "检查 pyproject.toml 和 uv cache 后重试: $0 $MODE"
}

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

  if [ ! -x "$VOICE_PYTHON/bin/python" ]; then
    if uv venv "$VOICE_PYTHON" --python "${VIDEO_VOICE_PYTHON_VERSION:-3.12}" >/dev/null 2>&1; then
      echo "创建共享音频环境: $VOICE_PYTHON"
    else
      note_missing "共享音频 Python 环境" "$VOICE_PYTHON" \
        "检查 uv 和 Python 版本后重试: $0 full-workspace"
    fi
  fi
  if [ -x "$VOICE_PYTHON/bin/python" ] && \
     ! "$VOICE_PYTHON/bin/python" -c 'import f5_tts' >/dev/null 2>&1; then
    if UV_CACHE_DIR="$UV_CACHE_DIR" uv pip install --python "$VOICE_PYTHON/bin/python" \
      "f5-tts==$F5_TTS_VERSION" >/dev/null; then
      echo "安装共享音频组件: f5-tts==$F5_TTS_VERSION"
    else
      note_missing "F5-TTS $F5_TTS_VERSION" "$VOICE_PYTHON" \
        "联网后重试: $0 full-workspace"
    fi
  fi
  if [ ! -x "$VOICE_PYTHON/bin/f5-tts_infer-cli" ]; then
    note_missing "F5-TTS 推理入口" "$VOICE_PYTHON/bin/f5-tts_infer-cli" \
      "运行: $0 full-workspace"
  fi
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

printf '本地初始化完成 (%s)\n工作区: %s\n资产库: %s\n节目: %s\n动画依赖: %s\nPython: %s\nuv 缓存: %s\n' \
  "$MODE" "$WORKSPACE_ROOT" "$ASSET_LIBRARY_ROOT" "$SHOWS_ROOT" "$ANIMATION_ROOT/node_modules" "$PYTHON_BIN" "$UV_CACHE_DIR"
printf '共享音频环境: %s\n' "$VOICE_PYTHON"
