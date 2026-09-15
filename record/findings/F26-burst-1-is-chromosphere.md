---
id: F26
date: 2026-09-06
phase: analysis
status: settled
---
# F26 — the burst 1 "diamond ring" is chromosphere, not photosphere

**Measured.** The bright limb feature in burst 1, against the C3 beads of e07b,
which are known photospheric continuum:

```
burst 1, ev-06     R 0.082  G 0.078  B 0.032    R/B 2.6    red excess +35%
C3 bead DSC07263   R 0.254  G 0.247  B 0.251    R/B 1.00   red excess  -0.3%
C3 bead DSC07249                                           red excess  +3.1%
```

Neither is saturated — peak channel values 0.08 and 0.25 against a ceiling of
1.0 — so the neutrality of the C3 beads is real and not clipping flattening the
colour. Both were shot at 1/4000 s; correcting for e07a's ISO 400 against
e07b's ISO 100, the C3 beads are about **12x brighter**.

Neutral R/B is continuum. R/B of 2.6 is H-alpha.

**Consequence.** No photosphere is showing in burst 1. The feature is a
chromospheric flash, which is why it is so much fainter than the beads at third
contact — and why "not as bright as the C3 beads" was the right instinct about
it.

**Corroborates F16 independently.** If the run began ~0.8 s after C2, the
photosphere was already occulted and the chromosphere is exactly what should
remain. A colour ratio and a contact timing are unrelated measurements reaching
the same conclusion.

**Rules out.** That the run opened before C2. It does not change the exclusion
rationale in MANIFEST.csv: a bright limb feature floods the inner corona with
glare whether it is chromospheric or photospheric, which is why those four
frames are excluded and why burst 1's ev+06 frame is not — at 1 s the inner
corona is saturated regardless, and that frame was kept for its outer corona.

**On the name.** F07, `final/01-diamond-ring/` and `export/diamond-ring.jpg` all
say "diamond ring", which is the ordinary term for this moment and worth
keeping. This records what the light is, not what to call it.

*verified_by:* channel means over the brightest 2% of the limb feature in
`out/single/DSC07167_ev-06_cal.fit` against
`e07b/out/calibrated/DSC07263.fit`
