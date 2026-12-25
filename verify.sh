#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=${VIDEO_WORKSPACE_ROOT:-$(CDPATH= cd -- "$ROOT/.." && pwd)}

"$ROOT/build.sh" full-init
cd "$ROOT"
[ -f runtime/manifest.json ] || { echo '缺少 runtime/manifest.json' >&2; exit 1; }
for directory in docs scripts templates tests runtime animation; do
  [ -d "$directory" ] || { echo "缺少目录: $directory" >&2; exit 1; }
done

if [ -n "$(git ls-files -ci --exclude-per-directory=.gitignore)" ] || \
   [ -n "$(git ls-files -- 资产库 节目 '*.tmp' '*/临时帧/*' '*/缓存/*')" ]; then
  echo '自动化仓库跟踪了外部资产、节目或生成文件' >&2
  exit 1
fi
for generated in animation/node_modules animation/.tmp animation/.home animation/.npm animation/交付 animation/核验; do
  if [ -e "$generated" ]; then
    echo "动画生成目录仍在仓库内: $generated" >&2
    exit 1
  fi
done
if git grep -qE '/Users/|视频制作/' -- scripts animation; then
  echo '脚本仍包含绝对路径或旧视频制作路径' >&2
  exit 1
fi

printf '仓库结构、跟踪文件和脚本路径检查通过\n工作区: %s\n' "$WORKSPACE_ROOT"
