---
id: F25
date: 2026-09-06
phase: analysis
status: open
awaiting: an explanation that survives being tested, or a measurement showing
  the excess is an artefact of how it is being measured rather than of the merge
---
# F25 — the merge is brighter than it should be where two rungs hand over

**Observed.** In the inner corona, where the weighting passes from one rung to
the next, the merged result sits above what either contributing rung predicts.
It shows as a faint loop of slightly raised brightness following the handover
radius, with a dip on its inner side.

Switching from nominal to measured exposure ratios (F20) reduced it by about a
quarter. It did not remove it.

**Three explanations tried, none of which held.**

- *Response non-linearity.* A correction fitted to the channel mean and applied
  to the colour cube made the artefact roughly twice as strong, and the
  correction itself had a dimensionality bug. Removed.
- *Weight-map sharpness.* Smoothing the per-rung weights (`--wsmooth`) softens
  the transition but does not change the integrated excess; it spreads it.
- *Disc masking interacting with the blur.* Ruled out by the ordering already
  documented in `05_enhance.py` — the tangential blur runs before its own mask.

**Why it is open, and why that is worth recording.** The remaining excess is
small and the products are usable, so this is not blocking. But three plausible
causes have been tested and eliminated, and that is exactly the information a
future attempt needs — otherwise the same three get tried again. F24 names a
fourth candidate that has not been tested: ev-06 enters the merge on an assumed
ratio rather than a measured one.

**Routed around, not solved (D09).** The finished corona blends a fast-rung
inner layer with the full-rung outer one, and the inner layer contains no ev+06
at all -- so the inner corona never passes through the handover that produces
this. The blend has no artefact. That is a demonstration that the merge's
weighting at that radius is where the problem lives, and it is the strongest
evidence here about the cause; it is not an explanation, which is why this stays
open.

**Not to be confused with** the sky floor of F23. That is a background level at
large radius; this is a local feature at a specific radius, in the inner corona
where the signal is strong.

*verified_by:* visible in `out/merged/all.fit`; the ratio comparison is
`--nominal-ratios` against the default in `analysis/04_merge.py`
