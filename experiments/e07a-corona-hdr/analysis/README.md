# analysis — corona HDR

Fully scripted, no GUI. Run the numbered steps in order.

```bash
python3 analysis/01_masters.py                        # ~5 min, once
python3 analysis/02_stack.py                          # ~10 min, when frames change
python3 analysis/03_shifts.py                         # ~30 s, when stacks change
python3 analysis/04_merge.py --low-sigma 2 --strength 1.8 --angle 12 --tag v1
```

Step 4 is the one you re-run while tuning; the others rarely change. Every
output gets a `.params.txt` beside it recording exactly what produced it.

| step | in | out |
|---|---|---|
| `01_masters.py` | `data/raw/{darks,flats,flat-darks,bias}` | `out/masters/` — 8 masters |
| `02_stack.py` | lights + masters | `out/stack-<rung>/<rung>_linear.fit` |
| `03_shifts.py` | the 5 stacks | `out/merge/shifts.json` |
| `04_merge.py` | stacks + shifts | `out/merge/corona_pellett_<tag>.fit` |

## Libraries

| | |
|---|---|
| `frames.py` | paths, the bracket definition, manifest selection |
| `siril.py` | the Siril adapter — commands over stdin, checks what was stacked |
| `align.py` | measure and apply a translation |
| `discfit.py` | fit the lunar disc |
| `fitsio.py` | minimal FITS read/write, no astropy |

## tools/

Diagnostics, not part of the pipeline.

| | |
|---|---|
| `calibrate_single_frame.py` | one raw → calibrated FITS + JPEG. `--no-flat` isolates the flat |
| `preview_fits.py` | a JPEG beside every FITS in a directory |
| `plot_disc_fit.py` | disc fits with overlays — the independent check on alignment |

## What the manifest controls

Nothing globs a directory. Two columns in `data/e07a-corona-hdr/MANIFEST.csv`
drive the pipeline, and both are human judgements that cannot be re-derived:

- **`exclude`** — drops a frame from masters, stacking and merging at once
- **`reference`** — the frame each rung is aligned against, one per rung

`record/verify/check_manifest.py` validates both.

## Settings that are not free choices

**No `-output_norm` on any stack, and `-nonorm` within a rung.** Normalisation
rescales a result to its own reference, which destroys the exposure ratios
between rungs — and those ratios are the entire basis of the merge.

**Debayer during calibration, never at conversion.** Demosaicing first applies
the dark and flat to interpolated pixels.

**Bias is built but unused.** The darks are exposure-matched, so they already
contain the read offset.

## Why these are the methods they are

See `record/findings/` — F01 to F04. In particular: registration uses
cross-correlation rather than phase correlation for a measured reason, the disc
is masked rather than aligned for a measured reason, and the reference frame is
a recorded judgement rather than an arbitrary pick.
