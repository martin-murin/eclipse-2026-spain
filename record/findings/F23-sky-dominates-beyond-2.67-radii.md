---
id: F23
date: 2026-09-06
phase: analysis
status: settled
---
# F23 — photometry from this data stops at 2.67 solar radii

**Measured.** The azimuthally binned profile of the merged HDR falls steeply and
then flattens. Taking the log–log slope, it goes shallower than −1 at **2.67
solar radii** (`corona.sky_crossover_rsun`), which is not the corona levelling off — it is residual sky and
scattered light becoming the dominant signal.

```
limb -> 2.67 R    81x fall     corona-dominated
2.67 R -> 4.2 R              sky-dominated; the profile describes the background
limb -> 4.2 R    104x         a number that mixes the two
```

Azimuthal asymmetry over the usable range: brightest at image PA 170°, 2.13×
the faintest at PA 55° (`corona.brightest_pa_deg`,
`corona.asymmetry_ratio`).

**Consequence.** Any brightness claim from this dataset is bounded at 2.67 R.
`renders/profile.py` shades the region beyond and quotes the 81× figure rather
than the 104×, which would have been the more impressive and less true one.

**Rules out.** Reading structure from the outer part of these merges. The
enhanced products still show streamers out there and they may well be real, but
this data cannot say so photometrically — an enhancement applies a
radius-varying gain, which is exactly what makes a sky floor look like corona.

Position angles are image angles. Nothing in this repo calibrates camera
rotation against the sky, so these are not solar north/east and no claim is made
about polar versus equatorial structure.

*verified_by:* `python3 analysis/renders/profile.py`, which prints the crossover
and marks it on the figure
