---
id: D05
date: 2026-09-06
phase: analysis
status: adopted
basis: verified
depends_on: [F20, F25]
experiment: e07a-corona-hdr
---
# D05 — Divide each rung by its measured exposure ratio, not its nominal one

**Context.** The merge scales every rung onto a common photometric scale before
combining them, and that scale is the whole basis of the HDR. It can come from
the EXIF shutter times, or be measured from the range where two rungs overlap.

**Decision.** Measure it. `--nominal-ratios` restores the EXIF values.

**Because.** The two disagree by −3.1% to +4.9% per step, accumulating to 6.8%
at ev+06 (F20). Where the weights cross, that disagreement prints a faint ring
around the inner corona; measuring the ratio from the overlap makes the rungs
agree there by construction, and cut the artefact by about a quarter (F25).

**What this does not claim.** That the shutter is the cause. Stack rejection
bias, residual background and sub-pixel misalignment all land in the same
number, and nothing here separates them. The decision rests on the rungs
agreeing with each other, which measuring achieves whatever the reason.

**Rejected.**
- Nominal ratios — leaves a visible artefact for the sake of a number the
  camera reports more precisely than it achieves
- Fitting a response curve — tried, made the artefact roughly twice as strong,
  and the correction had a dimensionality bug. Removed (F25)

**Consequences.** `ev-06` still enters on a nominal ratio, because its overlap
with `ev-03` has only 2847 usable pixels (F24). The innermost rung is therefore
the one place this decision does not reach — which is also where the residual
artefact lives.
