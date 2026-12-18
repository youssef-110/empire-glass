#!/bin/sh
# stack.sh <dir> <base.svg> <png> <w> <h> : render base + dir/L*.svg stacked as full-size images, like the desktop draws them
dir=$1; base=$2
{ echo '<!doctype html><html><body style="margin:0;background:#000;overflow:hidden"><div style="position:fixed;inset:0">'
  echo "<img src=\"file:///$(cygpath -m "$(realpath "$base")")\" style=\"position:absolute;inset:0;width:100%;height:100%\">"
  for f in $(ls "$dir"/L*.svg | sort -V); do echo "<img src=\"$(basename "$f")\" style=\"position:absolute;inset:0;width:100%;height:100%\">"; done
  echo '</div></body></html>'; } > "$dir/stack.html"
sh "$(dirname "$0")/render.sh" "$dir/stack.html" "$3" "$4" "$5"
