#!/usr/bin/env bash
# Can the host see the lens's physical controls?
#
# The lens runbook said no, which is why every lens check there is done
# by eye. Worth testing, because it decides whether a preflight script could
# ever verify the lens or whether a human has to look.
#
# HOW, and why not the obvious way: grepping the config tree for likely names
# does not answer this. A first version did, found `/main/actions/manualfocus`
# and a property called `Zoom`, and concluded the switches were visible -- but
# an action that drives the focus motor is not the AF/MF switch, and a property
# named Zoom is not the zoom ring's position. Names are not capabilities.
#
# So this changes nothing and asks YOU to move the controls, snapshotting the
# whole config each time. Whatever value moves when you flip a switch is a
# property that reflects that switch. Whatever does not move, cannot see it.
#
# Two baselines are taken first, with nothing touched, so that properties which
# drift on their own -- battery, temperature, clock -- can be discounted rather
# than mistaken for a result.
#
# INTERACTIVE. Camera ON, USB connected, PC Remote, lens attached.
set -uo pipefail
cd "$(dirname "$0")"
STAMP=$(date '+%Y%m%d-%H%M%S')
LOG="logs/usb-lens-visibility-$STAMP.log"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

snap() {   # snap NAME -- one "path = value" line per property
  gphoto2 --list-all-config 2>/dev/null | awk '
    /^\/main\// { path=$0; next }
    /^Current: / { if (path != "") { sub(/^Current: /,""); print path " = " $0; path="" } }
  ' | sort > "$WORK/$1"
}

changed() {  # changed FROM TO -- paths that differ, minus the known-noisy ones
  comm -13 "$WORK/$1" "$WORK/$2" | cut -d= -f1 | sed 's/ *$//' | sort -u \
    | comm -23 - "$WORK/noise"
}

{
  echo "# probe    usb-lens-visibility"
  echo "# started  $(date -Is)"
  echo "# gphoto2  $(gphoto2 --version 2>/dev/null | head -1)"
  echo "# camera   $(gphoto2 --auto-detect 2>/dev/null | sed -n '3p' | sed 's/  */ /g')"
  echo
} > "$LOG"

echo
echo "  Taking two baselines. Do not touch anything."
snap base1; sleep 2; snap base2
comm -13 "$WORK/base1" "$WORK/base2" | cut -d= -f1 | sed 's/ *$//' | sort -u > "$WORK/noise"
NOISE=$(wc -l < "$WORK/noise")
{ echo "--- properties that move on their own (discounted): $NOISE"; sed 's/^/    /' "$WORK/noise"; echo; } >> "$LOG"
echo "    $(wc -l < "$WORK/base2") properties read, $NOISE drift on their own"

declare -A SEEN
step() {   # step KEY PROMPT PREV
  local key="$1" prompt="$2" prev="$3"
  echo
  read -rp "  $prompt, then press ENTER: "
  snap "$key"
  local diff; diff=$(changed "$prev" "$key")
  if [ -n "$diff" ]; then
    SEEN[$key]=true
    { echo "--- after: $prompt"; echo "$diff" | sed 's/^/    changed: /'; echo; } >> "$LOG"
    echo "    visible — $(echo "$diff" | tr '\n' ' ')"
  else
    SEEN[$key]=false
    { echo "--- after: $prompt"; echo "    nothing changed"; echo; } >> "$LOG"
    echo "    not visible — nothing in the config moved"
  fi
}

step afmf "Flip the lens AF/MF switch to the other position" base2
step vc   "Flip the lens VC (stabilisation) switch"          afmf
step zoom "Zoom the lens from one end to the other"          vc
step limiter "Move the focus limiter switch"                 zoom

echo
echo "  Put the switches back: MF, VC off, limiter full range."
read -rp "  press ENTER when done: "

{
  echo "= RESULT ="
  echo "lens.afmf_switch_visible = ${SEEN[afmf]}"
  echo "lens.vc_switch_visible = ${SEEN[vc]}"
  echo "lens.zoom_position_visible = ${SEEN[zoom]}"
  echo "lens.focus_limiter_visible = ${SEEN[limiter]}"
  echo "lens.noisy_properties = $NOISE"
} >> "$LOG"

echo
echo "  wrote $LOG"
sed -n '/= RESULT =/,$p' "$LOG"
