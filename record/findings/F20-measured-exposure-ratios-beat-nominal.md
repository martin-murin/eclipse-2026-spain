---
id: F20
date: 2026-09-06
phase: analysis
status: settled
---
# F20 — the bracket's real exposure ratios are not the nominal ones

**Measured.** Each adjacent pair of rungs overlaps in a range where both are
valid, and the ratio between them can be measured there rather than assumed from
EXIF:

```
ev-03 -> ev+00   measured 8.079   nominal 8.333   -3.1%    310651 px
ev+00 -> ev+03   measured 7.869   nominal 7.500   +4.9%    839567 px
ev+03 -> ev+06   measured 8.146   nominal 8.000   +1.8%    970003 px
```

Chained outward from the reference rung, the error accumulates: `ev+06` ends up
**6.8% away** from where its nominal exposure would put it. A 3 EV step is not
exactly 8×, because a shutter is a mechanism and its actual open time differs
from the number the camera reports.

**Consequence.** The merge weights each rung by its exposure, so these ratios
are the basis of the whole HDR combination. Using measured ratios rather than
nominal reduced the inner-corona handover artefact by about 25%, and measured is
now the default in `04_merge.py`. `--nominal-ratios` restores the old behaviour
for comparison.

**Rules out.** Trusting EXIF shutter times for photometry at the few-percent
level. They are right to the precision the camera reports them and wrong at the
precision this merge needs.

*verified_by:* `python3 analysis/04_merge.py --low-sigma 2 --tag <x>`, which
prints the table above on every run
