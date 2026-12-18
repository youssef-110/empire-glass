#!/bin/sh
# render.sh <svg> <png> [w] [h] : headless Edge screenshot of an SVG file
w=${3:-1480}; h=${4:-1000}
prof="$(cygpath -w "$(cd "$(dirname "$0")/.." && pwd)/edge-prof")"
timeout 60 "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$prof" --screenshot="$(cygpath -w "$(realpath "$2" 2>/dev/null || echo "$PWD/$2")")" --window-size=$w,$h "file:///$(cygpath -m "$(realpath "$1")")" >/dev/null 2>&1
