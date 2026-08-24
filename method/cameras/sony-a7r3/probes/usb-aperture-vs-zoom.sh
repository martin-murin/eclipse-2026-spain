#!/usr/bin/env bash
# Does the aperture the camera offers depend on where the zoom is set?
#
# Two statements in this repo disagree.
#
#   the lens runbook: on a variable-aperture zoom the widest selectable f-number
#                  tells you the focal length -- if f/5 is offered you are not
#                  at 500 mm, because 500 mm is f/6.7 at its widest.
#   F12:           `f-number` advertises the full f/1 to f/64 range whatever is
#                  mounted, so a choice list says nothing about capability.
#
# Both cannot be right about the same list. The likely resolution is that the
# lens trick was seen on the camera's own display while F12 read gphoto2 -- but
# that is a guess, and this settles it.
#
# INTERACTIVE: you have to turn the zoom ring. Nothing else here needs a human.
#
# Camera ON, USB connected, PC Remote, lens attached.
set -uo pipefail
cd "$(dirname "$0")"
STAMP=$(date '+%Y%m%d-%H%M%S')
LOG="logs/usb-aperture-vs-zoom-$STAMP.log"

read_aperture() {   # $1 = label for the log
  local label="$1"
  local cur widest all fl
  all=$(gphoto2 --get-config f-number 2>/dev/null | sed -n 's/^Choice: [0-9]* //p' | tr '\n' ' ')
  cur=$(gphoto2 --get-config f-number 2>/dev/null | sed -n 's/^Current: //p')
  fl=$(gphoto2 --get-config focallength 2>/dev/null | sed -n 's/^Current: //p')
  # widest = numerically smallest f-number offered
  widest=$(printf '%s\n' $all | sed 's|^f/||' | grep -E '^[0-9.]+$' | sort -g | head -1)
  {
    echo "--- $label"
    echo "  focallength reported : ${fl:-(not exposed)}"
    echo "  f-number current     : $cur"
    echo "  f-number widest      : f/${widest:-?}"
    echo "  f-number choices     : $all"
    echo
  } >> "$LOG"
  echo "$widest"
}

{
  echo "# probe    usb-aperture-vs-zoom"
  echo "# started  $(date -Is)"
  echo "# gphoto2  $(gphoto2 --version 2>/dev/null | head -1)"
  echo "# camera   $(gphoto2 --auto-detect 2>/dev/null | sed -n '3p' | sed 's/  */ /g')"
  echo
} > "$LOG"

echo
echo "  Zoom the lens fully WIDE (150 mm)."
read -rp "  press ENTER when it is at 150 mm: "
W150=$(read_aperture "at 150 mm (widest end)")
echo "    widest offered: f/${W150:-?}"

echo
echo "  Now zoom fully LONG (500 mm)."
read -rp "  press ENTER when it is at 500 mm: "
W500=$(read_aperture "at 500 mm (long end)")
echo "    widest offered: f/${W500:-?}"

CHANGED=false
[ "$W150" != "$W500" ] && CHANGED=true

{
  echo "= RESULT ="
  echo "lens.widest_aperture_at_150mm = ${W150:-unknown}"
  echo "lens.widest_aperture_at_500mm = ${W500:-unknown}"
  echo "lens.aperture_list_tracks_zoom = $CHANGED"
} >> "$LOG"

echo
if $CHANGED; then
  echo "  the offered aperture DOES track the zoom -- the runbook check works"
else
  echo "  the offered aperture does NOT track the zoom -- the list is static (F12)"
fi
echo "  wrote $LOG"
