#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$(CDPATH= cd -- "$ROOT/.." && pwd)}
ASSET_LIBRARY_ROOT=${ASSET_LIBRARY_ROOT:-$WORKSPACE_ROOT/资产库}
VOICE_PRESET_ROOT=${VOICE_PRESET_ROOT:-$ASSET_LIBRARY_ROOT/音频/人声预设/v01}
VOICE_PYTHON=$VOICE_PRESET_ROOT/.local/python
REF_AUDIO=${1:?用法: $0 参考音频 参考文本 目标文本文件 输出目录}
REF_TEXT=${2:?用法: $0 参考音频 参考文本 目标文本文件 输出目录}
GEN_FILE=${3:?用法: $0 参考音频 参考文本 目标文本文件 输出目录}
OUTPUT_DIR=${4:?用法: $0 参考音频 参考文本 目标文本文件 输出目录}

[ -f "$REF_AUDIO" ] || { echo "参考音频不存在: $REF_AUDIO" >&2; exit 66; }
[ -f "$GEN_FILE" ] || { echo "目标文本文件不存在: $GEN_FILE" >&2; exit 66; }
[ -x "$VOICE_PYTHON/bin/f5-tts_infer-cli" ] || {
  echo "缺少共享 F5-TTS 环境，请先运行: $ROOT/setup-local.sh full-workspace" >&2
  exit 69
}

mkdir -p "$OUTPUT_DIR"
export HF_HOME=${F5_HF_HOME:-$VOICE_PRESET_ROOT/.local/huggingface}
exec "$VOICE_PYTHON/bin/f5-tts_infer-cli" \
  --model "${F5_MODEL:-F5TTS_v1_Base}" \
  --ref_audio "$REF_AUDIO" \
  --ref_text "$REF_TEXT" \
  --gen_file "$GEN_FILE" \
  --output_dir "$OUTPUT_DIR" \
  --no_legacy_text
