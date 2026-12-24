#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
WORKSPACE_ROOT=$(CDPATH= cd -- "$ROOT/.." && pwd)

"$ROOT/build.sh" full-init
cd "$ROOT"
[ -z "$(git remote)" ] || { echo '自动化仓库不应配置远程地址' >&2; exit 1; }
[ -f runtime/manifest.json ] || { echo '缺少 runtime/manifest.json' >&2; exit 1; }
for directory in docs scripts templates tests runtime animation; do
  [ -d "$directory" ] || { echo "缺少目录: $directory" >&2; exit 1; }
done

if find "$WORKSPACE_ROOT/资产库" "$WORKSPACE_ROOT/节目" \
  -path "$WORKSPACE_ROOT/资产库/.local" -prune -o \
  \( -type f \( -name '*.tmp' -o -name '*.pyc' \) \
  -o -type d \( -name 'node_modules' -o -name '.tmp' -o -name '.home' -o -name '.npm' -o -name '临时帧' -o -name '缓存' -o -name '.cache' \) \) \
  -print -quit | grep -q .; then
  echo '自动化仓库包含被排除的临时文件' >&2
  exit 1
fi
for generated in animation/node_modules animation/.tmp animation/.home animation/.npm; do
  if [ -e "$generated" ] && ! git check-ignore -q "$generated"; then
    echo "生成目录未被 .gitignore 排除: $generated" >&2
    exit 1
  fi
done
if find scripts animation \
  \( -path 'animation/node_modules' -o -path 'animation/.home' -o -path 'animation/.tmp' -o -path 'animation/.npm' -o -path 'animation/scene/.hyperframes' -o -path 'animation/交付' -o -path 'animation/核验' \) -prune \
  -o -type f -print0 | xargs -0 grep -nE '/Users/|视频制作/' >/dev/null 2>&1; then
  echo '脚本仍包含绝对路径或旧视频制作路径' >&2
  exit 1
fi

printf '迁移结构、脚本路径和无远程 Git 检查通过\n工作区: %s\n' "$WORKSPACE_ROOT"
