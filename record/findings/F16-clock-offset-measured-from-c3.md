---
id: F16
date: 2026-09-06
phase: analysis
status: settled
---
# F16 — the camera clock offset is measurable from C3, and it confirms the C2 anchor

**Measured.** e07b caught third contact. Sampling each frame's limb on its own
fitted disc gives the time light first appears at every position angle; removing
the smooth geometric trend leaves the lunar topography, and the trend itself is
the mean-limb tangency — which is what a predicted contact time refers to.

```
geometric C3        3.67 s after the first bead frame  (PA 335°)
first bead          2.89 s                             (PA 335°)
first frame clock   20:29:31   camera, whole seconds only
C3 predicted        20:31:51   from the site coordinates

offset = 135.8 ± 0.5 s        (D04 assumed 135 s)
                              `clock.offset_measured_s`
```

The 0.78 s between the first bead and C3 is real and must not be confused with
it: light through a deep valley arrives before contact, while a predicted C3
refers to a mean limb. Comparing the first bead against a predicted C3 would
bias the offset by most of a second, in a knowable direction.

**Consequence.** The clock offset stops being an assumption. D04 set it by
taking e07a's first light frame as C2, which could not then be used to argue
when the run started — it assumed the answer. e07b reaches the same number by a
route that never touches C2, so absolute times are now usable to about a second.

The two agree, and F07 is consistent with both: if the run really began at C2,
the first burst should still contain a bead, and it does.

**Rules out.** That the timestamps are circular. They are not, once e07b is in
evidence. Any document saying absolute times cannot be argued from this data is
now wrong.

It does not buy sub-second work. Three terms bound it: the camera stamps whole
seconds (±0.5 s, dominant), the predicted C3 is itself quoted to the second, and
"geometric C3 = minimum of a cubic over 36° of arc" is a model choice. Nothing
here supports a claim finer than ~1 s.

*verified_by:* `experiments/e07b-beads-a7r3/measurements/c3-timing.json`,
written by `analysis/renders/beadmap.py`; re-derived on every run by
`record/extract/analysis.py`
