---
id: F24
date: 2026-09-06
phase: analysis
status: open
awaiting: a merge restricted to the two fast rungs, where the overlap is not
  competing with three brighter ones -- or an accepted argument that 2847 px is
  enough to measure a ratio from
---
# F24 — the shortest pair of rungs has no measurable exposure ratio

**Measured.** F20 measures each adjacent pair's exposure ratio in the range
where both rungs are valid. Three of the four pairs have hundreds of thousands
of pixels to work with. The fourth does not:

```
ev-06 -> ev-03     2847 usable px      falls back to nominal
ev-03 -> ev+00   310651 usable px
ev+00 -> ev+03   839567 usable px
ev+03 -> ev+06   970003 usable px
```

At 1/4000 s the corona is barely recorded, so the region where ev-06 is above
the noise floor and ev-03 is below saturation is a thin annulus at the limb.
`04_merge.py` falls back to the nominal 8× there, and says so.

**Consequence.** The ev-06 rung enters the merge on an assumed ratio while every
other rung enters on a measured one. Since ev-06 contributes the innermost
corona and the prominences, this is exactly where the merge is least verified —
and plausibly related to the handover artefact recorded in F25.

**Why it is open.** Two ways forward, neither taken. A merge of only ev-06 and
ev-03 would give the pair a wider overlap to be measured in, because the
saturation ceiling is set by the brightest rung present. Or 2847 px may simply
be sufficient, and the fallback is over-cautious — that is a question about the
estimator's variance, not about the data.

*verified_by:* `python3 analysis/04_merge.py --low-sigma 2 --tag <x>`
