---
id: F19
date: 2026-09-06
phase: analysis
status: settled
---
# F19 — the green cast is in the flat, not in the enhancement

**Measured.** The cast is present in `out/stacked/<rung>.fit` — the plain
per-rung stacks, which have been calibrated and nothing else. It is therefore
upstream of `04_merge.py` and `05_enhance.py` alike, and cannot have been
introduced by either.

The flats were shot on twilight sky, which is blue. A flat divides the lights by
the optical response it measured, so a flat with a blue bias divides the blue
channel down and leaves everything green.

**Consequence.** The fix belongs in calibration — a colour-balanced flat, or a
channel normalisation applied when the master flat is built. Every product in
`e07a/out/` currently carries the cast, and it has been patched downstream three
separate times: SCNR in `renders/ladder.py` for display, in e07c's composite, and
in e07d's layer. Three patches for one upstream cause.

**Rules out.** Looking for it in `05_enhance.py`. That is where it would
naturally be sought, since the enhanced products are where it is most visible,
and it is not there — the plain stacks already have it.

It also explains why the `_green` variants in `out/final/` are worth keeping.
Correcting the cast pulls colour out of the prominences, which are genuinely far
redder than the corona, so the uncorrected version is the better source whenever
prominence colour is the subject. `renders/earth_scale.py --preset prominence`
uses one deliberately.

*verified_by:* the cast is visible in `out/stacked/*.jpg`, before any merge or
enhancement; the flats' colour is in `data/e07a-corona-hdr/raw/flats/`
