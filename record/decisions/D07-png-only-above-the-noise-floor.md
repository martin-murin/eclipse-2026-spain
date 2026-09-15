---
id: D07
date: 2026-09-06
phase: analysis
status: adopted
basis: verified
depends_on: [F18]
experiment: all
---
# D07 — Keep a PNG only where JPEG's error exceeds the image's own noise

**Context.** Every finished image exists as a hand-tuned edit that cannot be
regenerated. Keeping a lossless copy of each is safe and costs gigabytes;
keeping none risks losing real structure to compression.

**Decision.** Measure it per image. Keep the PNG where JPEG's error exceeds the
image's own noise floor; otherwise the JPEG at quality 95 with no chroma
subsampling is the export.

**Because.** Across seventeen pairs the ratio separates cleanly (F18): below
about 0.8 the loss is invisible and the tonal levels in a smooth region survive
intact; above 1.0 real structure goes. Three of seventeen exports needed a PNG,
all three the full merge — which is the cleanest image in the set and therefore
the one with nothing left to hide JPEG's error under.

**Rejected.**
- PNG for everything — 2.1 GB to protect fourteen images that measurably do not
  need it
- PNG for enhanced images — the intuitive rule, and wrong. `06-inner-pellett` is
  enhanced as hard as anything here and sits at 0.30, because its own grain
  swamps the codec
- 16-bit as a shared format — 180 MB against 27.7 MB for a file that renders
  identically, since nothing that displays an image uses the extra bits

**Consequences.** Masters stay 16-bit in `out/final/`, where re-editing might
need the headroom. Exports are 8-bit. Two PNGs in `07-blend/` have no JPEG
sibling and were kept for that reason, not by this rule.

**How to apply it.** Compare the two files, but first blur the signed difference
heavily — JPEG error averages to nothing, an edit does not. A first pass without
that guard measured a curves adjustment and concluded the opposite.
