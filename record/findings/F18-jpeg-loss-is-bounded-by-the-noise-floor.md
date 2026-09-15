---
id: F18
date: 2026-09-06
phase: analysis
status: settled
---
# F18 — JPEG costs nothing until the image is cleaner than JPEG's own error

**Measured.** Seventeen PNG/JPEG pairs of the same edit, comparing JPEG's error
against each image's own local noise:

```
04-corona-pellett  a6 b70    err 1.36  noise 0.85   ratio 1.60
04-corona-pellett  a6 b50    err 0.53  noise 0.49   ratio 1.09
06-inner-pellett   a6 b50    err 2.29  noise 6.25   ratio 0.37
07-blend                     err 1.44  noise 5.16   ratio 0.28
02-rungs           ev-06     err 2.79  noise 4.05   ratio 0.69
```

Below a ratio of about 0.8 the loss is invisible and the tonal levels in a
smooth region survive intact (159 → 159). Above 1.0 it is not: the full merge
loses real structure, and at quality 95 with no chroma subsampling — about as
careful as JPEG gets.

**Consequence.** The rule is not "PNG for masters" and not "PNG for enhanced
images". It is: **PNG where JPEG's error exceeds the image's own noise.** Of
seventeen exports, three needed it — all three of `04-corona-pellett`.

The mechanism is counter-intuitive and worth stating plainly: the *cleaner* the
image, the more JPEG costs. `04-corona-pellett` is the full merge, 40 frames
across five rungs, with a noise floor of 0.49 — nothing left for JPEG's error to
hide under. `06-inner-pellett` is enhanced just as hard but built from fewer,
shorter exposures, and its own grain (2.98–6.25) swamps anything JPEG does.

**Rules out.** Choosing a format by how the file was processed. Enhancement is
not the predictor; noise is. It also rules out 16-bit as a sharing format: the
same corona is 180 MB at 16-bit and 27.7 MB at 8-bit, and the two differ by
exactly zero once rendered, because nothing that displays an image uses the
extra bits.

**Beware comparing different edits.** A first pass measured 3.09 for
`06-inner-pellett` and concluded the opposite. The PNG and the JPEG had been
exported either side of a curves adjustment, so the number was the edit, not the
codec. Any such comparison needs a guard: blur the signed difference heavily —
JPEG error averages to nothing, an edit leaves a residual.

*verified_by:* the seventeen pairs under `e07a/out/final/`, with the drift guard
