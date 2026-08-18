#!/usr/bin/env bash
# raw2preview.sh -- RAW -> small JPEG previews. Experiment-agnostic.
#
#   method/lib/raw2preview.sh data/e07a-corona-hdr      whole experiment
#   method/lib/raw2preview.sh some/raws out/            plain dir -> dir
#   SIZE=4000 Q=90 method/lib/raw2preview.sh <dir>      override the tiers
#   J=4 method/lib/raw2preview.sh <dir>                 limit parallel jobs
#
# These are PREVIEWS, not data. They exist to be looked at -- to check focus,
# framing, cloud, a botched frame -- and are regenerated from the RAWs at any
# time. Nothing downstream should read them. Delete them freely.
#
# WHY THEY ARE SMALL
#
# JPEG spends its bits on high-frequency detail, and sensor noise IS high-
# frequency detail: uncorrelated pixel to pixel, so every 8x8 block needs its
# full set of DCT coefficients. A dark frame is almost pure noise, which makes
# it the worst case -- measured at 49 MB/frame full-res, against 11.7 MB for an
# actual corona light. The frames containing nothing cost 4x the frames
# containing the eclipse.
#
# Lowering quality barely helps (92 -> 85 took that 49 MB only to 37 MB): the
# encoder still has to describe every noisy pixel, just more coarsely.
# DOWNSCALING is what works, because averaging neighbouring pixels is a
# low-pass filter -- it removes the noise before the encoder ever sees it.
#
#     full-res q85      37.5 MB      quality alone: nearly useless
#     3000px   q88       5.3 MB
#     2048px   q85       0.8 MB      60x smaller than the original
#
# TIERS, by whether you will ever actually look at the frame
#
#     lights, flats            3000px q88   you inspect these: focus, gradients
#     darks, flat-darks, bias  1600px q82   these show nothing, by definition
#
# 4:2:0 chroma subsampling throughout -- free on a subject this close to
# monochrome. Frame type comes from the raw/<type>/ directory name; anything
# unrecognised gets the higher tier.
#
# Resumable: an existing non-empty .jpg is skipped, so Ctrl-C and re-run is safe.
# Handles ARW / CR2 / CR3 / NEF / DNG / RAF / ORF / RW2.
# Uses ImageMagick -- ffmpeg cannot decode ARW (no libraw, no Sony demosaic).

set -uo pipefail

BIG_SIZE=3000; BIG_Q=88     # lights, flats
SML_SIZE=1600; SML_Q=82     # darks, flat-darks, bias
J="${J:-$(nproc)}"

command -v convert >/dev/null || { echo "ImageMagick 'convert' not found"; exit 1; }

RAWEXT=( -iname '*.arw' -o -iname '*.cr2' -o -iname '*.cr3' -o -iname '*.nef'
         -o -iname '*.dng' -o -iname '*.raf' -o -iname '*.orf' -o -iname '*.rw2' )

tier_for() {  # frame-type dir name -> "size quality"
  case "$1" in
    darks|flat-darks|flat_darks|bias|dark-flats) echo "$SML_SIZE $SML_Q" ;;
    *)                                           echo "$BIG_SIZE $BIG_Q" ;;
  esac
}

SRC="${1:-}"
[[ -n "$SRC" && -d "$SRC" ]] || { echo "usage: raw2preview.sh <experiment-dir | raw-dir> [out-dir]"; exit 1; }
SRC="${SRC%/}"

# Two modes: an experiment dir (has raw/) walks its frame-type subdirs and
# applies a tier to each; anything else is a plain dir of RAWs.
declare -a SRCDIRS OUTDIRS SIZES QUALS
if [[ -d "$SRC/raw" ]]; then
  DST="${2:-$SRC/jpeg}"
  while IFS= read -r d; do
    read -r s q <<<"$(tier_for "$(basename "$d")")"
    SRCDIRS+=("$d"); OUTDIRS+=("$DST"); SIZES+=("$s"); QUALS+=("$q")
  done < <(find "$SRC/raw" -mindepth 1 -maxdepth 1 -type d | sort)
  (( ${#SRCDIRS[@]} )) || { echo "no frame-type subdirs under $SRC/raw"; exit 1; }
else
  DST="${2:-${SRC%/raw}/jpeg}"
  SRCDIRS+=("$SRC"); OUTDIRS+=("$DST"); SIZES+=("$BIG_SIZE"); QUALS+=("$BIG_Q")
fi
mkdir -p "$DST"

# Env overrides win over the tiers, so one flag re-renders everything alike.
for i in "${!SIZES[@]}"; do
  [[ -n "${SIZE:-}" ]] && SIZES[$i]="$SIZE"
  [[ -n "${Q:-}"    ]] && QUALS[$i]="$Q"
done

declare -a JOBS
NALL=0
for i in "${!SRCDIRS[@]}"; do
  while IFS= read -r f; do
    NALL=$((NALL+1))
    out="${OUTDIRS[$i]}/$(basename "${f%.*}").jpg"
    [[ -s "$out" ]] || JOBS+=("$f|$out|${SIZES[$i]}|${QUALS[$i]}")
  done < <(find "${SRCDIRS[$i]}" -maxdepth 1 \( "${RAWEXT[@]}" \) | sort)
done

echo "  source : $SRC   ($NALL raw)"
echo "  dest   : $DST"
for i in "${!SRCDIRS[@]}"; do
  printf '           %-12s %5spx  q%s\n' "$(basename "${SRCDIRS[$i]}")" "${SIZES[$i]}" "${QUALS[$i]}"
done
echo "  todo   : ${#JOBS[@]}   ($(( NALL - ${#JOBS[@]} )) already done)      jobs: $J"
echo
(( ${#JOBS[@]} )) || { echo "  nothing to do."; exit 0; }

one() {
  local f="${1%%|*}" r="${1#*|}"
  local out="${r%%|*}"; r="${r#*|}"
  local size="${r%%|*}" q="${r#*|}"
  convert "$f" -resize "${size}x" -quality "$q" -sampling-factor 4:2:0 "$out" 2>/dev/null
}
export -f one

BASE=$(find "$DST" -maxdepth 1 -iname '*.jpg' | wc -l)
printf '%s\n' "${JOBS[@]}" | xargs -P "$J" -I{} bash -c 'one "$@"' _ {} &
PID=$!

T0=$(date +%s)
while kill -0 $PID 2>/dev/null; do
  n=$(find "$DST" -maxdepth 1 -iname '*.jpg' | wc -l)
  d=$(( n - BASE )); (( d < 0 )) && d=0
  el=$(( $(date +%s) - T0 ))
  pct=$(( d * 100 / ${#JOBS[@]} )); fill=$(( pct * 40 / 100 ))
  bar=$(printf '%*s' "$fill" '' | tr ' ' '#')$(printf '%*s' $((40-fill)) '')
  if (( d > 0 && el > 0 )); then
    eta=$(( (${#JOBS[@]} - d) * el / d )); etas=$(printf '%dm%02ds' $((eta/60)) $((eta%60)))
  else etas='--'; fi
  printf '\r  [%s] %3d%%  %d/%d  ETA %s   ' "$bar" "$pct" "$d" "${#JOBS[@]}" "$etas"
  sleep 1
done
wait $PID
el=$(( $(date +%s) - T0 ))
printf '\r  [%s] 100%%  %d/%d  in %dm%02ds        \n\n' \
  "$(printf '%*s' 40 '' | tr ' ' '#')" "${#JOBS[@]}" "${#JOBS[@]}" $((el/60)) $((el%60))

# Per-type report: count, total, per-frame mean.
printf '  %-13s %6s %10s %12s\n' "type" "frames" "total" "per frame"
printf '  %-13s %6s %10s %12s\n' "----" "------" "-----" "---------"
GT=0; GN=0
for i in "${!SRCDIRS[@]}"; do
  n=0; tot=0
  while IFS= read -r f; do
    o="${OUTDIRS[$i]}/$(basename "${f%.*}").jpg"
    [[ -s "$o" ]] && { n=$((n+1)); tot=$((tot+$(stat -c%s "$o"))); }
  done < <(find "${SRCDIRS[$i]}" -maxdepth 1 \( "${RAWEXT[@]}" \) | sort)
  (( n )) || continue
  GT=$((GT+tot)); GN=$((GN+n))
  printf '  %-13s %6d %8.1f MB %9.2f MB\n' "$(basename "${SRCDIRS[$i]}")" "$n" \
    "$(bc -l <<<"$tot/1048576")" "$(bc -l <<<"$tot/1048576/$n")"
done
printf '  %-13s %6s %10s %12s\n' "" "------" "-----" ""
printf '  %-13s %6d %8.1f MB %9.2f MB\n' "TOTAL" "$GN" \
  "$(bc -l <<<"$GT/1048576")" "$(bc -l <<<"$GT/1048576/$GN")"
MISS=$(( NALL - GN ))
(( MISS > 0 )) && echo && echo "  WARNING: $MISS file(s) produced no output -- re-run to retry"
exit 0
