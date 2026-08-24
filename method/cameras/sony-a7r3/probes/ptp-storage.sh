#!/usr/bin/env bash
# Is the SD card reachable over PTP while the camera is in PC Remote mode?
#
# This decides whether tethered capture can ever write to the card, and whether
# bulk offload over USB is possible at all. Both were assumed for a long time on
# the strength of a sentence in a document; this produces the receipt.
#
# Camera must be ON, USB connected, USB mode = PC Remote.
set -uo pipefail
cd "$(dirname "$0")"
STAMP=$(date '+%Y%m%d-%H%M%S')
LOG="logs/ptp-storage-$STAMP.log"

{
  echo "# probe    ptp-storage"
  echo "# started  $(date -Is)"
  echo "# gphoto2  $(gphoto2 --version 2>/dev/null | head -1)"
  echo "# camera   $(gphoto2 --auto-detect 2>/dev/null | sed -n '3p' | sed 's/  */ /g')"
  echo
  echo "--- gphoto2 --summary"
  gphoto2 --summary 2>&1
  echo
  echo "--- gphoto2 --storage-info"
  gphoto2 --storage-info 2>&1
  echo
  echo "--- gphoto2 --list-files"
  gphoto2 --list-files 2>&1
} > "$LOG" 2>&1

# storage-info prints one "[Storage ...]" block per volume the camera exposes;
# list-files prints one "#N" line per file. Zero of both is the PC Remote case.
STORES=$(grep -c '^\[Storage' "$LOG" || true)
FILES=$(grep -cE '^#[0-9]+' "$LOG" || true)
VISIBLE=false
[ "$STORES" -gt 0 ] && VISIBLE=true

{
  echo
  echo "= RESULT ="
  echo "ptp.card_visible = $VISIBLE"
  echo "ptp.storage_entries = $STORES"
  echo "ptp.files_listed = $FILES"
} >> "$LOG"

echo "  wrote $LOG"
tail -5 "$LOG"
