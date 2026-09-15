---
id: F21
date: 2026-09-06
phase: analysis
status: settled
---
# F21 — a hand-edited export does not keep the geometry of the file it came from

**Measured.** `final/04-corona-pellett/pellett_a6_b50_s10_stretched_edit.png` and
`final/07-blend/blend.png` are the same 7968×5320 as the linear files behind
them, and both have the disc at **(3912, 2743)** — 167 px below the fitted
(3912, 2576). Confirmed independently by scanning for the masked disc's extent,
so it is the file that moved, not the fit.

`final/01-diamond-ring/alt_ev-03_stretched_green_edit.jpg` is worse: 3000×3000,
a square crop, with the limb measured at 496 px rather than 508 — a ~2.4%
reduction as well as a crop.

The radius survives the vertical shift (−1.2%), so scale is preserved where
position is not.

**Consequence.** Any measurement on a hand-edited file must re-fit the geometry
from that file. `renders/earth_scale.py` does, and refuses to draw if the fitted
radius disagrees with the recorded one by more than 3% — because a resize would
silently make its scale bar wrong while everything still looked fine.

**Rules out.** Inheriting `constants.DISC_CX/CY` into anything that has been
through GIMP. The constants describe the linear products; `final/` is editing
space and its files are not required to preserve anything.

It also rules out one tempting shortcut: correlating an edited file against its
linear source to recover the offset. That was tried, returned a confident-looking
peak 42× the median, and placed the disc 480 px from where it visibly is — a
zero-padded patch correlation is biased toward bright regions and its
peak-to-median ratio is not a significance test.

*verified_by:* disc extents measured directly in
`e07a/out/final/{04-corona-pellett,07-blend,01-diamond-ring}/`
