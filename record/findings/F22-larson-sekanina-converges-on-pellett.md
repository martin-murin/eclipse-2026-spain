---
id: F22
date: 2026-09-06
phase: analysis
status: settled
---
# F22 — Larson–Sekanina is not a third method here

**Measured.** Both filters measure a pixel against a rotated copy of its own
surroundings. Pellett takes the log-ratio against a tangential blur — a low-pass
removal. Larson–Sekanina subtracts two copies rotated by ±δ — a band-pass. As δ
shrinks the band narrows toward the same thing.

On this corona the two become visually indistinguishable well inside the useful
range: `ls --angle 2` and `pellett --angle 6` produce images that cannot be told
apart by eye at full resolution.

**Consequence.** LS is implemented and available as `--method ls`, and there is
no reason to sweep it as if it were an independent treatment. A parameter sweep
over Pellett's `--angle` already covers the space LS reaches.

**Rules out.** Producing an LS version of each product for comparison. It was
done; the results duplicated the Pellett ones. The 2.9 GB of `scratch/ls/` is
that exercise, and its conclusion is this line.

*verified_by:* `python3 analysis/05_enhance.py <merge> --method ls --angle 2`
against `--method pellett --angle 6`
