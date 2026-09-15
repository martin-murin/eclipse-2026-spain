---
id: D02
date: 2026-08-10
phase: preparation
status: adopted
basis: attested
attested_by: Martin
depends_on: [F02]
basis_note: criterion attested; coverage arithmetic verified
experiment: e07a-corona-hdr
---
# D02 — Cont. Bracket 3.0 EV × 5, base 1/60 at f/8 ISO 400

**Context.** The corona spans roughly 10^4 in brightness from limb to 2 solar
radii. No single exposure records it.

**Decision.** In-camera continuous bracket, 5 frames at 3.0 EV steps on a 1/60
base — `1/4000 · 1/500 · 1/60 · 1/8 · 1s`, a 12 EV span. Order `- > 0 > +` so
the fast rung fires first.

**Because.** 5 × 3.0 EV is the widest span the body offers in one burst, and one
held press fires all five (F02). At f/8, ISO 400 and ~3 stops of extinction, the
ladder puts a rung within one stop of every feature in Espenak's table from
prominences out to 4 R☉. Only the 6–8 R☉ outer corona is unreachable
(`exposure.uncovered`), and at 6° altitude sky background sets the floor out
there regardless of shutter speed.

The width is also insurance, and this is the part that decided it. Atmospheric
extinction is the one input that cannot be computed — `exposure.extinction_stops`
is a textbook figure for ~9 airmasses, not a measurement, and haze on the day
could move it a stop either way. A 12 EV span absorbs a 2-stop error in the
base: one end rung goes to waste and the subject is still covered. A 9-frame
1.0 EV bracket spans only 8 EV and has no such margin — the same 2-stop error
would put the outer corona outside the captured range, unrecoverably. Wide and
coarse beats narrow and fine when the anchor is uncertain.

**Rejected.**
- 9 frames at 1.0 EV — not offered with this drive mode
- Two bursts at different bases — doubles the time per ladder for finer steps
  that the merge does not need
- Interval shooting — mutually exclusive with bracketing on this body

**Consequences.** Step size is coarse, so each rung must be individually well
exposed; there is no redundancy between adjacent rungs. The 1 s rung saturates
the inner corona, which the merge must down-weight (F04).

*supersedes:* —
