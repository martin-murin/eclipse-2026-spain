#!/usr/bin/env bash
# How long does a tethered frame take, and does it arrive?
#
# F08 established that the card is invisible over PTP, so a frame captured over
# USB exists only in the camera's SDRAM until the host pulls it. That makes the
# two questions one measurement: how long a frame takes end to end, and whether
# it survives at all. A timing for a frame that never arrived is meaningless, so
# the count is not a second result -- it is what makes the first one mean
# anything.
#
# Both modes are run in the same session, against the same camera, so the
# comparison is not between two afternoons:
#
#   --trigger-capture              fires and does not download
#   --capture-image-and-download   fires and pulls the frame to the PC
#
# Frames land in scratch/, which is gitignored, and are COUNTED THERE. That is
# the whole point -- the arithmetic is over files on this disk, not over what
# the camera claims. `--filename` is mandatory rather than cosmetic: without it
# the frames go to the working directory and the count means nothing.
#
# Camera ON, USB connected, PC Remote, lens attached, cap ON (the exposures are
# irrelevant, only the transport is being measured).
#
#   probes/capture-timing.sh [frames]        default 10
set -uo pipefail
cd "$(dirname "$0")"
REPO="$(cd ../../../.. && pwd)"

# Pinned, because download time is mostly file size and an uncontrolled
# imagequality makes two runs incomparable. The rig shoots raw.
RIG_SHUTTER="1/60"; RIG_FNUM="f/8"; RIG_ISO="400"; RIG_IQ="RAW"
setup() {
  gphoto2 --set-config "shutterspeed=$RIG_SHUTTER" --set-config "f-number=$RIG_FNUM" \
          --set-config "iso=$RIG_ISO" --set-config "imagequality=$RIG_IQ" \
          >/dev/null 2>&1 || true
}
state() {
  for p in shutterspeed f-number iso imagequality; do
    printf '  %-14s %s\n' "$p" \
      "$(gphoto2 --get-config "$p" 2>/dev/null | sed -n 's/^Current: //p')"
  done
}
N="${1:-10}"
STAMP=$(date '+%Y%m%d-%H%M%S')
LOG="logs/capture-timing-$STAMP.log"
DEST="$REPO/scratch/capture-timing-$STAMP"
mkdir -p "$DEST/trigger" "$DEST/download"

count() { find "$1" -type f \( -iname '*.arw' -o -iname '*.jpg' \) | wc -l; }
med() { printf '%s\n' "$@" | sort -n | awk '{v[NR]=$1} END {print (NR%2)?v[(NR+1)/2]:(v[NR/2]+v[NR/2+1])/2}'; }

{
  echo "# probe    capture-timing"
  echo "# started  $(date -Is)"
  echo "# gphoto2  $(gphoto2 --version 2>/dev/null | head -1)"
  echo "# camera   $(gphoto2 --auto-detect 2>/dev/null | sed -n '3p' | sed 's/  */ /g')"
  echo "# frames   $N per mode"
  echo "# dest     ${DEST#$REPO/}"
  echo
  echo "camera set to:"
  :
} > "$LOG"
setup
{ state; echo; echo "--- mode 1: --trigger-capture  (fires, does not download)"; } >> "$LOG" 2>&1

TT=()
for i in $(seq 1 "$N"); do
  S=$(date +%s.%N)
  gphoto2 --trigger-capture >>"$LOG" 2>&1
  E=$(date +%s.%N)
  D=$(echo "$E - $S" | bc); TT+=("$D")
  printf '  frame %2d  %6.3f s\n' "$i" "$D" >> "$LOG"
done
# Anything this mode produced would have to have been written somewhere the host
# can see. Give it the chance and look.
sleep 2
gphoto2 --get-all-files --filename "$DEST/trigger/%f.%C" >>"$LOG" 2>&1 || true
TRIG_FILES=$(count "$DEST/trigger")

{
  echo "  triggered $N, retrievable afterwards: $TRIG_FILES"
  echo
  echo "--- mode 2: --capture-image-and-download"
} >> "$LOG"

DT=()
for i in $(seq 1 "$N"); do
  S=$(date +%s.%N)
  # Our own counter, not %f or %n -- see F13.
  gphoto2 --capture-image-and-download \
          --filename "$(printf '%s/download/frame%03d.%%C' "$DEST" "$i")" \
          >>"$LOG" 2>&1
  E=$(date +%s.%N)
  D=$(echo "$E - $S" | bc); DT+=("$D")
  printf '  frame %2d  %6.3f s\n' "$i" "$D" >> "$LOG"
done
DL_FILES=$(count "$DEST/download")
BYTES=$(du -sb "$DEST/download" 2>/dev/null | cut -f1)

{
  echo "  requested $N, landed on disk: $DL_FILES  ($(du -sh "$DEST/download" | cut -f1))"
  echo
  echo "= RESULT ="
  echo "capture.frames_requested = $N"
  echo "capture.trigger_only_retrieved = $TRIG_FILES"
  echo "capture.download_landed = $DL_FILES"
  echo "capture.trigger_median_s = $(med "${TT[@]}")"
  echo "capture.download_median_s = $(med "${DT[@]}")"
  echo "capture.download_bytes = ${BYTES:-0}"
} >> "$LOG"

echo "  wrote $LOG"
echo "  frames in ${DEST#$REPO/} (gitignored -- delete when done)"
sed -n '/= RESULT =/,$p' "$LOG"
