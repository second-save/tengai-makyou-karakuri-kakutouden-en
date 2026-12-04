#!/bin/sh
# Usage: ./apply.sh "/path/to/folder with the original .cue and .bin files"
# Needs xdelta3 (macOS: brew install xdelta, Debian/Ubuntu: apt install xdelta3).
set -e
SRC=${1:?usage: ./apply.sh /path/to/original/folder}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT="$HERE/Tengai Makyou - Dennou Karakuri Kakutouden (English)"
NAME="Tengai Makyou - Dennou Karakuri Kakutouden (Japan)"
command -v xdelta3 >/dev/null || { echo "xdelta3 not found"; exit 1; }
mkdir -p "$OUT"
cp "$SRC/$NAME.cue" "$SRC/$NAME (Track 01).bin" "$OUT/"
for n in 02 03 04 05 06 07 08 09 10 11 12 13; do
  echo "Patching track $n"
  xdelta3 -d -f -s "$SRC/$NAME (Track $n).bin" "$HERE/patches/Track $n.xdelta" "$OUT/$NAME (Track $n).bin"
done
echo "Done: $OUT"
