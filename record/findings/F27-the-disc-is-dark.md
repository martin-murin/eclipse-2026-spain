---
id: F27
date: 2026-09-06
phase: analysis
status: settled
---
# F27 — nothing is recorded inside the lunar disc, to 0.25% of the inner corona

**Measured.** Radial bins inside the disc on the ev+06 stack (1 s, the deepest
exposure), against a sky reference at 4.5–5.5 solar radii:

```
0.00-0.36 R    +0.00048 above sky      flat
0.36-0.72 R    +0.00051 -> +0.00064    rising
0.72-0.84 R    +0.00083
0.84-0.96 R    +0.014                  29x the centre
```

Two components. A **rise toward the limb**, which is unambiguously scattered
light from the inner corona bleeding inward — it tracks the limb, not the disc.
And a **flat pedestal** of about 0.00048 across the inner third, which is 0.25%
of the inner corona.

**What this does not settle.** Whether that pedestal is earthshine. The Moon is
new during a total eclipse, so its Earth-facing side is lit only by earthshine
and something ought to be there. But a broad instrumental scatter halo would
also be flat across a disc this small, and nothing in this data separates the
two. The pedestal is an upper bound on earthshine, not a detection of it.

**Consequence.** Masking the disc to zero costs nothing measurable. D06 assumes
that and never checked it; this is the check.

Any structure visible inside the disc in a stretched product is scattered light
or noise, not lunar surface. It should not be interpreted, and it is a reason to
mask rather than to stretch harder.

**Rules out.** Recovering earthshine from this dataset. A longer exposure would
not help — the limit is scattered light from a corona five orders of magnitude
brighter sitting a few hundred pixels away, not photon noise.

It also corrects a comment: `e07d/analysis/02_composite.py` says "earthshine is
faint but the Moon is not a hole" beside `MOON_LEVEL = 0.035`. That level is a
rendering choice that makes the composite read well. It is not measured, and it
is about 70x the pedestal above.

*verified_by:* radial bins inside `r < 1.0` on `out/stacked/ev+06.fit`, against
the sky annulus at 4.5–5.5 R
