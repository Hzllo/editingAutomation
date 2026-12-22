#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
"$ROOT/setup-local.sh"
"$ROOT/check.sh"
printf '本地构建检查通过\n'
