---
id: F06
date: 2026-08-18
phase: analysis
status: settled
---
# F06 — The reference frame choice is real, and it is a judgement

**Observed.** An automated pipeline picking the middle frame of each rung as
the alignment reference produced a visible bright ring around the limb in the
merged result. Using the frames chosen by hand in Siril removed it.

**Why.** Every other frame is matched *against* the reference, so a soft or
unrepresentative reference degrades all of them. Residual improvement, middle
frame vs hand-chosen:

| rung | middle | hand-chosen |
|---|---|---|
| ev+03 | 1% | 9% |
| ev+06 | 35% | 42% |

**Recorded.** `reference=true` in `MANIFEST.csv`, one frame per rung. This is
the only place that choice survives — it cannot be re-derived from the files.
`checks/manifest.py` enforces exactly one per rung, on a light, never also
excluded.

**Not the cause**, though each looked plausible and was acted on before being
tested: the alignment itself (disc centres agreed to 1.2 px), the disc mask
radius, and the stacking normalisation mode. The method that found it was
re-running both input sets through identical code — the only experiment that
isolates the variable.

**Related.** `-norm=addscale` rescales a rung to its own reference frame, so the
reference also sets absolute brightness: the same 7 frames stacked 45% brighter
under a different reference. For an HDR ladder that is a hazard — it is the same
class of error as `-output_norm`, one level down.

*verified_by:* `analysis/02_stack.py`, `out/merge/corona_pellett_{manual,python,ref}_test.fit`
