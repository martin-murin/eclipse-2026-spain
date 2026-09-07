# e07a — corona HDR

A five-rung exposure bracket through totality, merged into one linear image of
the corona. The deepest dataset of the expedition, and the one the other
experiments borrow from.

**12 August 2026, 20:30:09–20:31:17 CEST** — 68 s of the 102 s of totality,
from 40°57'00.6"N 1°25'30.7"W (`site.sexagesimal`, `eclipse.totality_s`).
Sony A7R III, 500 mm, f/8, ISO 400, on a tripod. Fired over Bluetooth from a laptop, one held shutter press per burst.

```
EV −6   1/4000     chromosphere, prominences
EV −3   1/500      inner corona, limb detail
EV  0   1/60       mid corona
EV +3   1/8        outer streamers
EV +6   1 s        faintest corona, limb blown
```

12 bursts × 5 rungs = 60 lights, of which 40 survive exclusion. 60 darks shot
27 minutes later at the same bracket, 33 flats by hand, 28 flat-darks, 16 bias.

## Why a bracket at all

The subject spans more dynamic range than the sensor does. The corona at the
limb is roughly 2000× the brightness of the corona at two solar radii, so no
single exposure holds both — the shortest rung records prominences and nothing
else, the longest records outer streamers with the limb blown out. Neither is a
failure; each is one octave of a subject that does not fit in one frame.

`out/figures/exposure-ladder.png` is that argument in one image.

## The directories

| | |
|---|---|
| `capture/` | what the camera was told to do. `settings.md` holds the site, the four contact times and the bracket; `eclipse` is the script that ran, mode 555 |
| `logs/` | the capture-script logs, including the 10 August rehearsals and the runs that produced the darks and the rejected flats. See `logs/README.md` |
| `data/` | symlink to `data/e07a-corona-hdr/`. `MANIFEST.csv` is the single source of truth — nothing globs a directory |
| `analysis/` | the pipeline. `01`–`05` are a chain; `renders/` and `tools/` are not. See `analysis/README.md` |
| `out/` | everything produced, ordered by processing stage |

## out/

```
masters/    master dark per rung, flat, bias
single/     individual calibrated frames, linear
stacked/    one FITS per rung, linear
merged/     rung combinations, linear
enhanced/   NOT linear — gain varies per pixel
figures/    measured figures, regenerated and never hand-edited
final/      editing space: the Siril stretch and the GIMP work
scratch/    Siril working dirs, delete freely
```

The boundary that matters is between `merged` and `enhanced`: everything up to
and including a merge is photometrically linear, and an enhancement applies a
spatially varying gain, so it is not. Anything measuring brightness must read
from the linear side — `renders/profile.py` refuses an enhanced file for
exactly this reason.

`final/` is the other boundary. Everything else in `out/` is generated and gets
deleted and rebuilt; `final/` is made by hand and cannot be regenerated, because
the stretch is hand-tuned and does not follow from the linear file.

## final/ — the finished subjects

| | subject |
|---|---|
| `01-diamond-ring` | the bead at C2, from burst 1 — `ev-06` (bead photometrically real) and `ev-03` (brighter, bead 41% compressed) |
| `02-rungs` | each exposure stacked and stretched on its own |
| `03-corona-plain` | the full merge, no enhancement — three interpretations |
| `04-corona-pellett` | the full merge, Pellett a6 at b50 / b70 / b50 + soft 1.0 |
| `05-inner-plain` | the fast-rung merge, no enhancement |
| `06-inner-pellett` | the fast-rung merge, Pellett a4 b70 and a6 b50 |
| `07-blend` | inner and outer layers composited by radius |

Naming: `<source>_stretched.fit` is Siril's output, `_edit.xcf` the GIMP
project, `_edit.jpg` / `.png` the export. Each directory also holds a symlink to
its linear source, so the provenance of a hand-edited file is one hop away.

### The `_green` suffix

Marks the version **before** green-noise correction: it still carries the cast
from flats shot on blue twilight sky. Kept deliberately alongside the corrected
version, because the correction pulls colour out of the prominences, which are
far redder than the corona. On some frames that contrast is worth more than a
neutral sky — `renders/earth_scale.py --preset prominence` uses the `_green`
version for precisely that reason.

## What was measured

| | |
|---|---|
| lunar disc | 508.12 px, fitted in the merge |
| plate scale | 500.2 px per solar radius, so Earth is 9.2 px |
| corona falloff | 81× from the limb to 2.67 solar radii, beyond which residual sky dominates |
| asymmetry | brightest at image PA 170°, 2.13× the faintest at 55° |

Figures in `out/figures/`; the scripts that make them are in `analysis/renders/`.

## Related

- **e07b** — Baily's beads at C3, 29 s after this run ends. Shares this
  experiment's master flat.
- **e07c** — the beads composited onto this corona.
- **e07d** — this corona composited into a landscape frame.
- `record/` — the claims, findings and decisions behind the method.
