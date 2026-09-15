---
id: F04
date: 2026-08-18
phase: analysis
status: settled
---
# F04 — Apparent disc size depends on exposure; the disc is ~1% elliptical

**Measured**, fitting the limb in each rung of the same aligned data:

| exposure | fitted radius | median deviation |
|---|---|---|
| 1/4000 | 510.8 px | 1.69 |
| 1/500 | 508.4 | 2.60 |
| 1/60 | 508.2 | 2.53 |
| 1/8 | 504.4 | 4.78 |
| 1 s | 494.0 | 5.42 |

**Reading.** The radius shrinks *monotonically* with exposure — 17 px across the
ladder. The Moon cannot change size in 72 s and the lens did not zoom; what
changes is where brightness crosses the detection threshold, as the inner
corona glares over the limb.

**Therefore.** Do NOT fit a scale transform to make the discs agree. That would
distort real corona geometry to compensate for a photometric effect. The
correction is isotropic; the glare is not.

**Separately**, all five rungs show the *same* ~1% ellipticity, same phase — so
it is real geometry, not glare. Most likely differential atmospheric refraction:
the Sun was at ~6° altitude, airmass ≈ 9. It appears tilted rather than vertical
because the EQ mount rotated the frame by the parallactic angle.

**Practical note.** Report the MEDIAN deviation of a circle fit, not the RMS. A
single failed ray put a 667 px outlier into an otherwise 1.7 px fit and made the
best rung look like the worst.

*verified_by:* `analysis/tools/plot_disc_fit.py` → `out/disc-fit/`
