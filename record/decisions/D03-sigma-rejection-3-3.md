---
id: D03
date: 2026-08-21
phase: analysis
status: adopted
basis: default
revisit: measure rejected-pixel counts at 2/2 vs 3/3 per rung, ev+03 first
depends_on: []
experiment: e07a-corona-hdr
sets:
  stack.rejection: "rej 3 3"
  stack.sigma_low: 3.0
  stack.sigma_high: 3.0
---
# D03 — Stack with Winsorized sigma clipping at 3σ / 3σ

**Context.** Every `stack` call needs a rejection setting: masters (darks,
flats, flat-darks, bias) and the corona lights alike. The value was never
chosen — Siril's default was typed and repeated.

**Decision.** Adopt `rej 3 3` explicitly, for masters and lights both, as a
single constant fed from this file. Winsorized sigma clipping, the type Siril
uses when none is named.

**Because.** No reason beyond the default having produced usable stacks. This
entry exists to record that the value is unexamined rather than justified, and
to give it one definition instead of two copies.

**Rejected.** Nothing was compared. `2 2` (tighter) and `winsorized`/`linear`
alternatives are untested.

**Consequences.** `stack.rejection` is generated into `analysis/constants.py`
and imported by `01_masters.py` and `02_stack.py`, so changing it here changes
both. The weak case is `ladder.ev+03.frames_kept` — sigma clipping across 3
frames estimates a standard deviation from 3 samples and barely functions;
whatever it is doing on that rung is unmeasured. Masters have 20+ frames each
and are not at risk.

*supersedes:* —
