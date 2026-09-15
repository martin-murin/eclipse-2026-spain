---
id: F03
date: 2026-08-18
phase: analysis
status: settled
---
# F03 — The Moon moves against the corona; no single shift aligns both

**Measured.** Over the 72 s totality run the lunar disc drifts by up to ~180 px
relative to the corona. The mount tracked the Sun, so the corona is fixed and
the Moon crosses it.

**Consequence.** A translation-only registration must choose. Align on the
corona and the limb smears; align on the Moon and the corona smears. Both are
correct answers to different questions, and neither is a defect.

**What we chose.** Align on the Moon within a rung (fitted disc centres agree to
1.2 px afterwards, from 30.4 px unaligned), then mask the disc out of the final
composite. Pellett's published recipe does the same and says why: "add a black
disk to mask misalignments."

**What this rules out.** Any attempt to make both sharp, including per-rung
scaling or higher-order transforms. It is not a registration quality problem.

*verified_by:* `analysis/tools/plot_disc_fit.py`, `analysis/discfit.py`
