#!/usr/bin/env bash
# Does changing a setting before a frame cost what changing a setting costs?
#
# F09 measured a bare --set-config at ~2.4 s, almost all of it the driver
# polling until the camera reports the new value back. That raises a question
# the eclipse would have cared about: when the very next thing you do is take a
# picture, is that wait paid, and does the frame come out with the new setting?
#
# Two modes, alternating the shutter on every frame of mode B so each one is a
# real change:
#
#   A   --capture-image-and-download                        (baseline)
#   B   --set-config shutterspeed=X --capture-image-and-download   (one call)
#
# The difference is what a setting change costs when it is attached to a
# capture. Then every mode-B frame's EXIF is read back and compared against what
# was asked for -- because a change that is fast but does not take effect is
# worse than one that is slow.
#
# Camera ON, USB connected, PC Remote, lens attached, cap on.
#
#   probes/set-then-capture.sh [frames]     default 6
set -uo pipefail
cd "$(dirname "$0")"
REPO="$(cd ../../../.. && pwd)"
N="${1:-6}"
STAMP=$(date '+%Y%m%d-%H%M%S')
LOG="logs/set-then-capture-$STAMP.log"
DEST="$REPO/scratch/set-then-capture-$STAMP"
mkdir -p "$DEST/plain" "$DEST/changed"

BASE="1/60"; ALT="1/500"
BASE_S=0.01666667; ALT_S=0.002

setup() {
  gphoto2 --set-config "shutterspeed=$BASE" --set-config "f-number=f/8" \
          --set-config "iso=400" --set-config "imagequality=RAW" >/dev/null 2>&1 || true
}
med() { printf '%s\n' "$@" | sort -n | awk '{v[NR]=$1} END {print (NR%2)?v[(NR+1)/2]:(v[NR/2]+v[NR/2+1])/2}'; }
trap 'echo "  interrupted -- restoring"; setup' INT TERM EXIT

{
  echo "# probe    set-then-capture"
  echo "# started  $(date -Is)"
  echo "# gphoto2  $(gphoto2 --version 2>/dev/null | head -1)"
  echo "# camera   $(gphoto2 --auto-detect 2>/dev/null | sed -n '3p' | sed 's/  */ /g')"
  echo "# frames   $N per mode      shutter $BASE <-> $ALT"
  echo
} > "$LOG"
setup

echo "  A: capture only, $N frames"
echo "--- A: --capture-image-and-download" >> "$LOG"
A=()
for i in $(seq 1 "$N"); do
  s=$(date +%s.%N)
  gphoto2 --capture-image-and-download \
          --filename "$(printf '%s/plain/frame%03d.%%C' "$DEST" "$i")" >>"$LOG" 2>&1
  e=$(date +%s.%N); d=$(echo "$e - $s" | bc); A+=("$d")
  printf '  %2d  %6.3f s\n' "$i" "$d" >> "$LOG"
done
MED_A=$(med "${A[@]}")
{ echo "  median $MED_A s"; echo; } >> "$LOG"

echo "  B: set shutter + capture, $N frames"
echo "--- B: --set-config shutterspeed=... --capture-image-and-download" >> "$LOG"
B=(); WANT=()
for i in $(seq 1 "$N"); do
  if [ $((i % 2)) -eq 1 ]; then V="$ALT"; W="$ALT_S"; else V="$BASE"; W="$BASE_S"; fi
  WANT+=("$W")
  s=$(date +%s.%N)
  gphoto2 --set-config "shutterspeed=$V" --capture-image-and-download \
          --filename "$(printf '%s/changed/frame%03d.%%C' "$DEST" "$i")" >>"$LOG" 2>&1
  e=$(date +%s.%N); d=$(echo "$e - $s" | bc); B+=("$d")
  printf '  %2d  asked %-8s %6.3f s\n' "$i" "$V" "$d" >> "$LOG"
done
MED_B=$(med "${B[@]}")
{ echo "  median $MED_B s"; echo; } >> "$LOG"

# --- did the frames actually come out with what was asked for? --------------
echo "--- EXIF read back from mode B" >> "$LOG"
OK=0; SEEN=0
for i in $(seq 1 "$N"); do
  F=$(printf '%s/changed/frame%03d.arw' "$DEST" "$i")
  [ -f "$F" ] || { printf '  %2d  MISSING\n' "$i" >> "$LOG"; continue; }
  SEEN=$((SEEN+1))
  GOT=$(python3 exif_shutter.py "$F" | cut -f2)
  W="${WANT[$((i-1))]}"
  if awk -v a="$GOT" -v b="$W" 'BEGIN{exit !(a>0 && b>0 && a/b<1.02 && b/a<1.02)}'; then
    OK=$((OK+1)); M="ok"
  else
    M="MISMATCH"
  fi
  printf '  %2d  asked %-12s got %-12s %s\n' "$i" "$W" "$GOT" "$M" >> "$LOG"
done

PLAIN=$(find "$DEST/plain" -iname '*.arw' | wc -l)
OVER=$(echo "$MED_B - $MED_A" | bc)
{
  echo
  echo "= RESULT ="
  echo "capture.plain_median_s = $MED_A"
  echo "capture.set_then_capture_median_s = $MED_B"
  echo "capture.set_overhead_s = $OVER"
  echo "capture.plain_landed = $PLAIN"
  echo "capture.changed_landed = $SEEN"
  echo "capture.setting_applied = $OK"
} >> "$LOG"

setup
trap - INT TERM EXIT
echo "  wrote $LOG"
sed -n '/= RESULT =/,$p' "$LOG"
