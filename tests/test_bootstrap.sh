#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TEMP_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/video-bootstrap.XXXXXX")
trap 'rm -rf "$TEMP_ROOT"' EXIT HUP INT TERM

# 目录测试只使用临时工具占位，避免 full-init 下载模型和 CLI。
tools="$TEMP_ROOT/tools"
mkdir -p "$tools/animation/node_modules/.bin" "$tools/animation/node_modules/gsap/dist" \
  "$tools/f5-tts/bin" "$tools/huggingface"
for command in ffmpeg ffprobe whisper-cli blender f5-tts/bin/python f5-tts/bin/f5-tts_infer-cli \
  animation/node_modules/.bin/hyperframes; do
  printf '#!/bin/sh\nexit 0\n' >"$tools/$command"
  chmod +x "$tools/$command"
done
touch "$tools/animation/node_modules/gsap/dist/gsap.min.js" "$tools/huggingface/.f5-models-ready"
echo test >"$tools/ggml-small-q5_1.bin"

for mode in simple-init full-init; do
  (
    export VIDEO_WORKSPACE_ROOT="$TEMP_ROOT/$mode" VIDEO_LOCAL_TOOLS="$tools"
    export ASSET_LIBRARY_ROOT="$VIDEO_WORKSPACE_ROOT/外部 资产库" VIDEO_SHOWS_ROOT="$VIDEO_WORKSPACE_ROOT/节目"
    unset VIDEO_ANIMATION_LOCAL_ROOT F5_TTS_ROOT F5_HF_HOME BLENDER_BIN WHISPER_MODEL_PATH
    "$ROOT/setup-local.sh" "$mode"
    for directory in 品牌 原始素材 生成素材 参考 模板 音频 脚本 .local; do
      [ -d "$ASSET_LIBRARY_ROOT/$directory" ]
    done
    [ -d "$VIDEO_SHOWS_ROOT" ]
    [ "$(cat "$ASSET_LIBRARY_ROOT/清单.json")" = '[]' ]
    [ -s "$ASSET_LIBRARY_ROOT/.local/catalog.sqlite3" ]
    "$ROOT/.local/.venv/bin/python" "$ROOT/scripts/catalog.py" check
    printf '[ ]\n' >"$ASSET_LIBRARY_ROOT/清单.json"
    "$ROOT/setup-local.sh" "$mode"
    [ "$(cat "$ASSET_LIBRARY_ROOT/清单.json")" = '[ ]' ]
    rm "$ASSET_LIBRARY_ROOT/清单.json"
    if "$ROOT/.local/.venv/bin/python" "$ROOT/scripts/catalog.py" init 2>"$TEMP_ROOT/missing.log"; then
      echo '已有索引时不应以空清单覆盖遗失的登记' >&2
      exit 1
    fi
    grep -q '恢复原清单' "$TEMP_ROOT/missing.log"
    [ ! -f "$ASSET_LIBRARY_ROOT/清单.json" ]
  ) >"$TEMP_ROOT/$mode.log"
done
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

printf 'simple-init / full-init 空工作区及重复初始化自测通过\n'
