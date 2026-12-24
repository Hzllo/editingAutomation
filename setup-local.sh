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
LOCAL_TOOLS_ROOT=${VIDEO_LOCAL_TOOLS:-$ASSET_LIBRARY_ROOT/.local}
ANIMATION_LOCAL_ROOT=${VIDEO_ANIMATION_LOCAL_ROOT:-$LOCAL_TOOLS_ROOT/animation}
ANIMATION_NODE_MODULES=$ANIMATION_LOCAL_ROOT/node_modules
ANIMATION_HOME=$ANIMATION_LOCAL_ROOT/home
ANIMATION_TMP=$ANIMATION_LOCAL_ROOT/tmp
ANIMATION_NPM_CACHE=$ANIMATION_LOCAL_ROOT/npm-cache
WHISPER_MODEL=${WHISPER_MODEL_PATH:-$LOCAL_TOOLS_ROOT/ggml-small-q5_1.bin}
F5_ROOT=${F5_TTS_ROOT:-$LOCAL_TOOLS_ROOT/f5-tts}
F5_HF_HOME=${F5_HF_HOME:-$LOCAL_TOOLS_ROOT/huggingface}
F5_TTS_VERSION=${F5_TTS_VERSION:-1.2.0}
BLENDER_VERSION=${BLENDER_VERSION:-4.5.18}
BLENDER_ROOT=$LOCAL_TOOLS_ROOT/blender-$BLENDER_VERSION
BLENDER_BIN=${BLENDER_BIN:-$LOCAL_TOOLS_ROOT/blender}
MODE=${1:-simple-init}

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
  simple-init|full-init) ;;
  *)
    echo "用法: $0 [simple-init|full-init]" >&2
    exit 64
    ;;
esac

mkdir -p "$ASSET_LIBRARY_ROOT" "$ASSET_LIBRARY_ROOT/.local" \
  "$ASSET_LIBRARY_ROOT/生成素材" "$ASSET_LIBRARY_ROOT/音频" \
  "$ASSET_LIBRARY_ROOT/参考" "$ASSET_LIBRARY_ROOT/模板" "$ASSET_LIBRARY_ROOT/脚本" \
  "$ASSET_LIBRARY_ROOT/音频/人声预设" "$LOCAL_TOOLS_ROOT" "$SHOWS_ROOT"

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
  mkdir -p "$ANIMATION_LOCAL_ROOT"
  cp "$ANIMATION_ROOT/package.json" "$ANIMATION_ROOT/package-lock.json" "$ANIMATION_LOCAL_ROOT/"
  if [ ! -x "$ANIMATION_NODE_MODULES/.bin/hyperframes" ] || \
     [ ! -f "$ANIMATION_NODE_MODULES/gsap/dist/gsap.min.js" ]; then
    if command -v npm >/dev/null 2>&1; then
      mkdir -p "$ANIMATION_HOME" "$ANIMATION_TMP" "$ANIMATION_NPM_CACHE"
      echo "准备动画依赖: npm ci --ignore-scripts --no-audit --no-fund"
      (
        cd "$ANIMATION_LOCAL_ROOT"
        HOME="$ANIMATION_HOME" TMPDIR="$ANIMATION_TMP" \
          npm_config_cache="$ANIMATION_NPM_CACHE" \
          npm ci --ignore-scripts --no-audit --no-fund
      ) || note_missing "动画依赖" "$ANIMATION_NODE_MODULES" \
        "检查 npm 网络或缓存后重试: $0 $MODE"
    else
      note_missing "npm" "$PATH" "安装 Node.js/npm 后重试: $0 $MODE"
    fi
  fi
  [ -x "$ANIMATION_NODE_MODULES/.bin/hyperframes" ] || \
    note_missing "HyperFrames" "$ANIMATION_NODE_MODULES/.bin/hyperframes" \
      "运行: $0 $MODE"
  [ -f "$ANIMATION_NODE_MODULES/gsap/dist/gsap.min.js" ] || \
    note_missing "GSAP" "$ANIMATION_NODE_MODULES/gsap/dist/gsap.min.js" \
      "运行: $0 $MODE"
fi

"$PYTHON_BIN" -c 'import PIL' >/dev/null 2>&1 || {
  note_missing "项目虚拟环境中的 Pillow" "$VENV" \
    "检查 pyproject.toml 和 uv cache 后重试: $0 $MODE"
}

if [ "$MODE" = simple-init ]; then
  [ -f "$ASSET_LIBRARY_ROOT/清单.json" ] || \
    echo "提示: 缺少资产清单 $ASSET_LIBRARY_ROOT/清单.json；接入外部资产库后运行: $0 full-init" >&2
  tool_available ffmpeg || \
    echo "提示: 缺少 FFmpeg，搜索 $LOCAL_TOOLS_ROOT/ffmpeg 和 PATH；完整验收前请接入本地工具" >&2
  tool_available ffprobe || \
    echo "提示: 缺少 ffprobe，搜索 $LOCAL_TOOLS_ROOT/ffprobe 和 PATH；完整验收前请接入本地工具" >&2
  tool_available whisper-cli || \
    echo "提示: 缺少 whisper-cli，搜索 $LOCAL_TOOLS_ROOT/whisper-cli 和 PATH；完整验收前请接入本地工具" >&2
  [ -s "$WHISPER_MODEL" ] || \
    echo "提示: 缺少 whisper 模型，搜索 ${WHISPER_MODEL}；不要在 bootstrap 中生成生产资产" >&2
fi

if [ "$MODE" = full-init ]; then
  [ -f "$ASSET_LIBRARY_ROOT/清单.json" ] || \
    note_missing "资产清单 清单.json" "$ASSET_LIBRARY_ROOT" \
      "接入已登记的外部资产库后设置 ASSET_LIBRARY_ROOT，再运行: $0 full-init"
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

  if [ ! -x "$F5_ROOT/bin/python" ]; then
    if uv venv "$F5_ROOT" --python "${VIDEO_VOICE_PYTHON_VERSION:-3.12}" >/dev/null 2>&1; then
      echo "创建共享音频环境: $F5_ROOT"
    else
      note_missing "共享音频 Python 环境" "$F5_ROOT" \
        "检查 uv 和 Python 版本后重试: $0 full-init"
    fi
  fi
  if [ -x "$F5_ROOT/bin/python" ] && \
     ! "$F5_ROOT/bin/python" -c 'import f5_tts' >/dev/null 2>&1; then
    if UV_CACHE_DIR="$UV_CACHE_DIR" uv pip install --python "$F5_ROOT/bin/python" \
      "f5-tts==$F5_TTS_VERSION" >/dev/null; then
      echo "安装共享音频组件: f5-tts==$F5_TTS_VERSION"
    else
      note_missing "F5-TTS $F5_TTS_VERSION" "$F5_ROOT" \
        "联网后重试: $0 full-init"
    fi
  fi
  if [ ! -x "$F5_ROOT/bin/f5-tts_infer-cli" ]; then
    note_missing "F5-TTS 推理入口" "$F5_ROOT/bin/f5-tts_infer-cli" \
      "运行: $0 full-init"
  fi
  if [ -x "$F5_ROOT/bin/python" ] && [ -x "$F5_ROOT/bin/f5-tts_infer-cli" ] && \
     [ ! -f "$F5_HF_HOME/.f5-models-ready" ]; then
    mkdir -p "$F5_HF_HOME"
    if HF_HOME="$F5_HF_HOME" "$F5_ROOT/bin/python" -c \
      'from huggingface_hub import snapshot_download; snapshot_download("SWivid/F5-TTS", allow_patterns=["F5TTS_v1_Base/*", "README.md", ".gitattributes"]); snapshot_download("charactr/vocos-mel-24khz")'; then
      : > "$F5_HF_HOME/.f5-models-ready"
      echo "F5-TTS 模型已下载到: $F5_HF_HOME"
    else
      note_missing "F5-TTS 模型和 Vocos" "$F5_HF_HOME" \
        "联网后重试: $0 full-init"
    fi
  fi
  if [ ! -x "$BLENDER_BIN" ]; then
    case "$(uname -s):$(uname -m)" in
      Darwin:arm64)
        blender_tmp=$(mktemp -d "${TMPDIR:-/tmp}/blender.XXXXXX")
        blender_dmg="$blender_tmp/blender-$BLENDER_VERSION.dmg"
        blender_sum="$blender_tmp/blender-$BLENDER_VERSION.sha256"
        blender_url="https://download.blender.org/release/Blender4.5/blender-$BLENDER_VERSION-macos-arm64.dmg"
        blender_sum_url="https://download.blender.org/release/Blender4.5/blender-$BLENDER_VERSION.sha256"
        if curl -fsSL "$blender_url" -o "$blender_dmg" && \
           curl -fsSL "$blender_sum_url" -o "$blender_sum"; then
          expected=$(awk '$2 == "blender-'"$BLENDER_VERSION"'-macos-arm64.dmg" {print $1}' "$blender_sum")
          actual=$(shasum -a 256 "$blender_dmg" | awk '{print $1}')
          if [ -n "$expected" ] && [ "$expected" = "$actual" ]; then
            mount_point="$blender_tmp/mount"
            mkdir -p "$mount_point" "$BLENDER_ROOT"
            if hdiutil attach -nobrowse -readonly "$blender_dmg" -mountpoint "$mount_point" >/dev/null && \
               ditto "$mount_point/Blender.app" "$BLENDER_ROOT/Blender.app" && \
               hdiutil detach "$mount_point" >/dev/null; then
              cat > "$BLENDER_BIN" <<EOF
#!/bin/sh
exec "$BLENDER_ROOT/Blender.app/Contents/MacOS/Blender" "\$@"
EOF
              chmod +x "$BLENDER_BIN"
              echo "Blender CLI 已安装到: $BLENDER_BIN"
            else
              note_missing "Blender CLI" "$BLENDER_BIN" "检查 DMG 挂载和解压后重试"
            fi
          else
            note_missing "Blender 下载校验" "$blender_dmg" "重新下载官方文件后重试"
          fi
        else
          note_missing "Blender 下载" "$blender_url" "检查网络后重试: $0 full-init"
        fi
        rm -rf "$blender_tmp"
        ;;
      *)
        note_missing "Blender CLI" "$BLENDER_BIN" \
          "当前初始化仅配置 macOS arm64，请提供对应平台的 BLENDER_BIN"
        ;;
    esac
  fi
  [ -x "$BLENDER_BIN" ] || note_missing "Blender CLI" "$BLENDER_BIN" \
    "运行: $0 full-init"
fi

if [ "$missing" -gt 0 ]; then
  printf '初始化存在 %s 个缺项:%b\n' "$missing" "$missing_items" >&2
  if [ "$MODE" = simple-init ]; then
    echo 'simple-init 已创建目录并保留可继续构建的代码环境；接入资产后运行 full-init。' >&2
    exit 0
  fi
  echo 'full-init 未完成，退出码 2；先按上面的下一步命令补齐缺项。' >&2
  exit 2
fi

printf '本地初始化完成 (%s)\n工作区: %s\n资产库: %s\n节目: %s\n动画依赖: %s\nPython: %s\nuv 缓存: %s\n' \
  "$MODE" "$WORKSPACE_ROOT" "$ASSET_LIBRARY_ROOT" "$SHOWS_ROOT" "$ANIMATION_NODE_MODULES" "$PYTHON_BIN" "$UV_CACHE_DIR"
printf '共享工具目录: %s\nF5-TTS 环境: %s\nBlender CLI: %s\n' "$LOCAL_TOOLS_ROOT" "$F5_ROOT" "$BLENDER_BIN"
