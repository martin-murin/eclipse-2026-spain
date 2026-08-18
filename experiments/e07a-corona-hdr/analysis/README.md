# analysis — corona HDR

Fully scripted, no GUI. Four numbered steps, run in order.

```bash
python3 analysis/01_masters.py                # ~5 min   once
python3 analysis/02_stack.py                  # ~10 min  when frames change
python3 analysis/03_shifts.py                 # ~30 s    when stacks change
python3 analysis/04_merge.py --tag v1         # ~2 min   tune freely
```

Step 4 is re-run repeatedly while tuning; the others rarely change. Every
output carries a `.params.txt` recording the values that produced it, so any
version is reproducible.

```
data/raw ──01──▶ out/masters/
         ──02──▶ out/stack-<rung>/<rung>_linear.fit
         ──03──▶ out/merge/shifts.json
         ──04──▶ out/merge/corona_pellett_<tag>.fit
```

---

## Parameters

`04_merge.py` produces the image. `--show` prints the current defaults.

### shape of the enhancement

| flag | default | what it does |
|---|---|---|
| `--angle` | 8.0 | width of the tangential blur, in degrees. **The main aesthetic knob.** Small keeps fine radial detail only; large preserves broader structure. Useful range 6-30 |
| `--strength` | 1.2 | how hard the detail is pushed onto the brightness envelope. 1.2 is gentle, 1.8 pronounced, 2.2 strong |
| `--clamp` | 1.5 | ceiling on the log-ratio, in log units. Higher gives more aggressive detail; lower suppresses hot speckle. Unclamped this reached 10.9 — a factor of 57 000 — and produced pixels 3000× brighter than anything real |
| `--min-conf` | 0.35 | how much of the blur window must be real data before any enhancement is applied. Higher suppresses artefacts near the frame edges |

### which exposures contribute

| flag | default | what it does |
|---|---|---|
| `--low-sigma` | 4.0 | noise floor, in sky sigmas. **2 is the working value** — at the default of 4 the 1/4000 rung contributes 0%, so the sharpest frame in the ladder is silently absent |
| `--sat` | 0.15 | hard ceiling on any rung's usable signal. Lower values make the long exposures hand over to shorter ones earlier |
| `--envelope` | `merge` | `merge` = exposure-weighted combination of all five (correct radiometry). `long` = the 1 s rung alone, as in Pellett's original recipe |

### output scaling

| flag | default | what it does |
|---|---|---|
| `--norm-pct` | 99.99 | which percentile maps to 0.9. **Needed at all** because 32-bit FITS is read as [0,1] and outliers otherwise make the whole image render black. 99.9 gives a brighter result at the cost of more clipping |
| `--tag` | — | suffix for the output filename; variants sit side by side |

`--strength` and `--norm-pct` partly cancel: stronger detail raises the
percentile, which scales the result back down. A stronger setting can therefore
appear darker. Comparisons should be made on the linear FITS statistics rather
than on previews at a fixed stretch.

### geometry — measured each run; override only if the fit misbehaves

| flag | default | |
|---|---|---|
| `--cx --cy --rdisc` | fitted | the lunar disc, fitted on the reference rung each run. It was hardcoded once and broke silently when the stacks changed |
| `--nr --ntheta` | 1400 / 2880 | polar resampling resolution for the tangential blur |

---

## The other steps

**`02_stack.py`** — calibrate, align and stack one rung.

```bash
python3 analysis/02_stack.py                # all five
python3 analysis/02_stack.py ev+00 ev+06    # named rungs only
python3 analysis/02_stack.py --keep         # keep scratch frames for inspection
```

**`03_shifts.py`** — cross-rung alignment into `shifts.json`.

```bash
python3 analysis/03_shifts.py                    # measure
python3 analysis/03_shifts.py --ref ev+03        # different reference rung
python3 analysis/03_shifts.py --from-siril       # adopt a manual Siril registration instead
```

`shifts.json` holds five integer pairs — readable, diffable, and editable by
hand if a measurement looks wrong.

**`01_masters.py`** takes no options. Flat-dark → flat → five darks → bias.

---

## Example: sweeping the main knob

```bash
# current working settings
python3 analysis/04_merge.py --low-sigma 2 --strength 1.8 --angle 12 --tag base

# sweep the main knob
for a in 6 12 20 30; do
  python3 analysis/04_merge.py --low-sigma 2 --strength 1.8 --angle $a --tag a$a
done

# then stretch and look
python3 analysis/tools/preview_fits.py out/merge
```

Stretching is deliberately not automated. The merge output is linear; `asinh`
in Siril (250 to 1500) brings it into a range where curves are controllable.
The final tone is set by hand.

---

## What the manifest controls

Nothing globs a directory. Two columns in `data/e07a-corona-hdr/MANIFEST.csv`
drive every stage. Both are human judgements that cannot be re-derived from
the files:

- **`exclude`** — drops a frame from masters, stacking and merging at once
- **`reference`** — the frame each rung is aligned against, exactly one per rung

`record/verify/check_manifest.py` validates both.

---

## Libraries and tools

| | |
|---|---|
| `frames.py` | paths, the bracket definition, manifest selection |
| `siril.py` | the Siril adapter — commands over stdin |
| `align.py` | measure and apply a translation |
| `discfit.py` | fit the lunar disc |
| `fitsio.py` | minimal FITS read/write, no astropy |

| tool | |
|---|---|
| `tools/calibrate_single_frame.py FRAME` | one raw → calibrated FITS + JPEG. `--no-flat` isolates the flat: an artefact present with it and absent without it originates there |
| `tools/preview_fits.py DIR` | a JPEG beside every FITS. Classifies linear vs stretched from pixel statistics, since Siril writes no HISTORY for sequence stretches |
| `tools/plot_disc_fit.py` | disc fits with overlays. `--raw` shows them unaligned. The independent check on alignment; a correlation method cannot grade itself |

---

## Settings that are not free choices

**No `-output_norm` on any stack, `-nonorm` within a rung.** Normalisation
rescales a result to its own reference frame, destroying the exposure ratios
between rungs — and those ratios are the entire basis of the merge.

**Debayer during calibration, never at conversion.** Demosaicing first applies
the dark and flat to interpolated pixels.

**Bias is built but unused.** The darks are exposure-matched, so they already
contain the read offset.

## Why the methods are what they are

`record/findings/` — F01 to F04. Registration uses cross-correlation rather than
phase correlation for a measured reason; the disc is masked rather than aligned
for a measured reason; the reference frame is a recorded judgement rather than
an arbitrary pick.
