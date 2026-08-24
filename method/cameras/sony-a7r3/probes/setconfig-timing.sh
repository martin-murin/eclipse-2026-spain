#!/usr/bin/env bash
# How long does gphoto2 take to change a camera setting over USB?
#
# Every value below is hardcoded to what the rig actually does. Choosing them
# from the camera's own choice lists does not work -- see F12.
#
# Six measurements. The first four are one property at a time. The last two ask
# whether changing several at once costs the sum or something less.
#
# imagequality is not a "transport baseline": the camera has work to do for that
# too. It is here as a cheaper operation to compare against, nothing more.
#
# Camera ON, USB connected, PC Remote, lens attached. Nothing is captured.
# Restores the rig configuration on entry, on exit, and on Ctrl-C.
#
#   probes/setconfig-timing.sh [repeats]     default 3
#   probes/setconfig-timing.sh --restore     put the camera back, measure nothing
set -uo pipefail
cd "$(dirname "$0")"

RIG_SHUTTER="1/60";  ALT_SHUTTER="1/500"     # the 3 EV bracket step that was shot
RIG_FNUM="f/8";      ALT_FNUM="f/11"         # one stop, both within the lens
RIG_ISO="400";       ALT_ISO="800"           # one stop
RIG_IQ="RAW";        ALT_IQ="RAW+JPEG (X.Fine)"   # the rig shoots raw

restore() {
  # imagequality is in here because this probe changes it.
  gphoto2 --set-config "shutterspeed=$RIG_SHUTTER" \
          --set-config "f-number=$RIG_FNUM" \
          --set-config "iso=$RIG_ISO" \
          --set-config "imagequality=$RIG_IQ" >/dev/null 2>&1 || true
}
state() {
  for p in shutterspeed f-number iso imagequality; do
    printf '  %-14s %s\n' "$p" \
      "$(gphoto2 --get-config "$p" 2>/dev/null | sed -n 's/^Current: //p')"
  done
}
trap 'echo "  interrupted -- restoring"; restore' INT TERM EXIT

if [ "${1:-}" = "--restore" ]; then
  echo "  found:"; state; restore; echo "  restored:"; state
  trap - INT TERM EXIT; exit 0
fi

N="${1:-3}"
STAMP=$(date '+%Y%m%d-%H%M%S')
LOG="logs/setconfig-timing-$STAMP.log"

{
  echo "# probe    setconfig-timing"
  echo "# started  $(date -Is)"
  echo "# gphoto2  $(gphoto2 --version 2>/dev/null | head -1)"
  echo "# camera   $(gphoto2 --auto-detect 2>/dev/null | sed -n '3p' | sed 's/  */ /g')"
  echo "# repeats  $N"
  echo
  echo "found the camera in:"; state
} > "$LOG" 2>&1
restore
{ echo "restored before measuring:"; state; echo; } >> "$LOG" 2>&1

declare -A MEDIAN
med() { printf '%s\n' "$@" | sort -n | awk '{v[NR]=$1} END {print (NR%2)?v[(NR+1)/2]:(v[NR/2]+v[NR/2+1])/2}'; }

# measure NAME LABEL -- then pairs of "prop=A" "prop=B" args, alternating sets
measure() {
  local name="$1" label="$2"; shift 2
  local -a A=() B=() T=()
  while [ $# -gt 0 ]; do A+=("--set-config" "$1"); B+=("--set-config" "$2"); shift 2; done
  echo "--- $label" >> "$LOG"
  local i s e d
  for i in $(seq 1 "$N"); do
    s=$(date +%s.%N)
    if [ $((i % 2)) -eq 1 ]; then gphoto2 "${B[@]}" >/dev/null 2>&1
    else                          gphoto2 "${A[@]}" >/dev/null 2>&1; fi
    e=$(date +%s.%N)
    d=$(echo "$e - $s" | bc); T+=("$d")
    printf '  %2d  %6.3f s\n' "$i" "$d" >> "$LOG"
  done
  gphoto2 "${A[@]}" >/dev/null 2>&1
  MEDIAN[$name]=$(med "${T[@]}")
  { echo "  median ${MEDIAN[$name]} s"; echo; } >> "$LOG"
  printf '  %-24s %7.3f s\n' "$label" "${MEDIAN[$name]}"
}

echo "  measuring, $N repeats each:"
measure shutterspeed "shutterspeed"  "shutterspeed=$RIG_SHUTTER" "shutterspeed=$ALT_SHUTTER"
measure aperture     "f-number"      "f-number=$RIG_FNUM"        "f-number=$ALT_FNUM"
measure iso          "iso"           "iso=$RIG_ISO"              "iso=$ALT_ISO"
measure control      "imagequality"  "imagequality=$RIG_IQ"      "imagequality=$ALT_IQ"
measure two          "shutter + iso" "shutterspeed=$RIG_SHUTTER" "shutterspeed=$ALT_SHUTTER" \
                                     "iso=$RIG_ISO"              "iso=$ALT_ISO"
measure three        "shutter + f + iso" "shutterspeed=$RIG_SHUTTER" "shutterspeed=$ALT_SHUTTER" \
                                         "f-number=$RIG_FNUM"        "f-number=$ALT_FNUM" \
                                         "iso=$RIG_ISO"              "iso=$ALT_ISO"

restore
{ echo "restored after measuring:"; state; echo; } >> "$LOG" 2>&1
{
  echo "= RESULT ="
  echo "setconfig.repeats = $N"
  for k in shutterspeed aperture iso control two three; do
    echo "setconfig.${k}_median_s = ${MEDIAN[$k]}"
  done
} >> "$LOG"

trap - INT TERM EXIT
echo "  wrote $LOG"
