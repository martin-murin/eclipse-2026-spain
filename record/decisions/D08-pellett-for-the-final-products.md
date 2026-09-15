---
id: D08
date: 2026-09-06
phase: analysis
status: adopted
basis: attested
attested_by: Martin
depends_on: [F22]
experiment: e07a-corona-hdr
---
# D08 — Pellett is the enhancement the finished corona images use

**Context.** `05_enhance.py` offers three methods. All three were run on the
same merge and compared at full resolution.

**Decision.** Pellett, at `--angle 6 --blend 0.5 --soft 1.0`, for the corona
products that get finished and exported. NRGF and LS remain available.

**Because.** Judged by eye, Pellett gives the best streamer detail on this
corona. That is a preference, not a measurement, and it is recorded as one.

The comparison is narrower than it looks. LS is not a third option — it
converges on Pellett as its rotation shrinks, and `ls --angle 2` is
indistinguishable from `pellett --angle 6` here (F22). So the real choice was
Pellett against NRGF, and Pellett won it.

**Rejected.**
- **NRGF** — equalises brightness *and* contrast per annulus, which is the
  right instinct for showing faint outer structure uniformly. On this data it
  flattens the streamers Pellett keeps separated. Kept as the default in
  `05_enhance.py` because it is the more conservative filter, not because it is
  the one used
- **LS** — see F22. Available, no reason to sweep

**Consequences.** `export/corona-enhanced.png` is `pellett_a6_b50_s10`.
`out/final/04-corona-pellett/` holds the three Pellett variants that were
finished; `05-inner-plain` and `03-corona-plain` exist to show what the
enhancement is doing against an unenhanced reference.

The `s10` in the name is `--soft 1.0` rather than the 2.0 default: a harder
response, chosen at the same time and by the same means.
