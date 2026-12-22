#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p 核验
sh local.sh cp node_modules/gsap/dist/gsap.min.js scene/
sh local.sh hyperframes render scene --format png-sequence --fps 29 -w 3 -o .tmp/frames --no-browser-gpu > 核验/render.log 2>&1
sh local.sh python3 compose.py
sh local.sh python3 verify.py > 核验/验证.txt
cat 核验/验证.txt
