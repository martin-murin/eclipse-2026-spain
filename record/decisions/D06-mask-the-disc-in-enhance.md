---
id: D06
date: 2026-09-06
phase: analysis
status: adopted
basis: attested
attested_by: Martin
depends_on: [F04]
experiment: e07a-corona-hdr
sets:
  mask.fraction: 0.985
---
# D06 — Mask the lunar disc in the enhancement, not in the merge

**Context.** The merged edge is a blend of five limb positions: glare shrinks
the apparent disc as exposure grows, so the rungs disagree about where the limb
is by about 17 px (F04). A merged image shown as a picture needs that covered.
Both `04_merge.py` and `05_enhance.py` could do it.

**Decision.** `05_enhance.py` masks by default, at 0.985 of the fitted radius.
`04_merge.py` does not, and `--mask-disc` there is for the other use — a plain
merge shown as a picture rather than fed onward.

**Because.** Masking is presentation, and doing it earlier destroys the limb the
next stage needs. Two concrete failures follow from masking too early:

- `05_enhance.py` fits the disc on its input. A disc already zeroed gives it
  nothing to fit.
- Pellett's tangential blur runs *before* its own mask. Fed a disc of zeros it
  smears them outward across the limb and prints a dark rim exactly where the
  prominences are.

0.985 stays just inside the fit, so the chromosphere and prominences survive. It
is the same fraction Pellett's own recipe uses.

**Rejected.**
- Mask in the merge, so every downstream product inherits it — costs the limb
  for everything, to save one flag on the products that want it
- No mask anywhere — the five-boundary edge reads as blurred, and Pellett's
  recipe answers this directly: "add a black disk to mask misalignments"

**Consequences.** The linear merges keep their limb, which is why
`renders/profile.py` can measure inward to 1.0 R and why the `_masked` variants
exist separately for viewing.
