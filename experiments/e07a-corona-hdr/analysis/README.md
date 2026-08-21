# analysis — corona HDR

Fully scripted, no GUI. Five numbered steps, run in order.

```bash
python3 analysis/01_masters.py                       # ~5 min   once
python3 analysis/02_stack.py                         # ~10 min  when frames change
python3 analysis/03_shifts.py                        # ~30 s    when stacks change
python3 analysis/04_merge.py --low-sigma 2 --tag v1  # ~2 min   combine exposures
python3 analysis/05_enhance.py out/merge/corona_linear_v1.fit \
        --method pellett --blend 0.5 --tag v1        # ~1 min   reveal structure
```

Step 5 is re-run repeatedly while tuning; 04 rarely changes and 01-03 almost
never. Every output carries a `.params.txt` recording the values that produced
it, so any version is reproducible.

```
data/raw ──01──▶ out/masters/
         ──02──▶ out/stack-<rung>/<rung>_linear.fit
         ──03──▶ out/merge/shifts.json
         ──04──▶ out/merge/corona_linear_<tag>.fit        linear radiance
         ──05──▶ out/merge/..._<method>_<tag>.fit         structure revealed
```

The split matters: **04 decides which exposure to believe at each pixel; 05
decides what to show.** Keeping them apart means the enhancement can be re-run
against a fixed, physically meaningful merge, and two enhancement methods can be
compared on identical input.

---

## Parameters — 05_enhance.py

Structure enhancement. `--method` selects how the detail field is computed;
everything after is shared.

```bash
python3 analysis/05_enhance.py <linear.fit> --method pellett --blend 0.5
python3 analysis/05_enhance.py <linear.fit> --method nrgf --blend 0.4 --tag soft
python3 analysis/05_enhance.py <linear.fit> --report     measure, write nothing
```

### method

| | |
|---|---|
| `pellett` | tangential unsharp masking: blur around the disc at constant radius, take the log-ratio. Radial structure survives because the smoothing never crosses radii. Currently gives the best streamer detail |
| `nrgf` | normalizing radial graded filter: `(I − μ(r)) / σ(r)` per annulus. Dividing by σ removes the *contrast* falloff as well as the brightness falloff, so faint outer structure is equalised too |

### strength

| flag | default | |
|---|---|---|
| `--blend` | 0.5 | how hard the detail is applied. The gain is `exp(blend · tanh(field/soft))`, so it is strictly positive and bounded by `exp(±blend)` — 0.5 brightens or darkens by at most 1.65× |
| `--soft` | 2.0 | how many σ count as "a lot" before the response saturates. Larger is gentler on extreme deviations |
| `--clip` | 6.0 | hard ceiling on the field, in σ |

An earlier linear form, `data × (1 + blend·field)`, drove anything below −1.4σ
negative and clipped it to black, killing faint structure rather than dimming
it. The exponential form cannot.

### method-specific

| flag | default | |
|---|---|---|
| `--angle` | 12.0 | *pellett*: tangential blur width in degrees. The main aesthetic knob, useful range 6–30 |
| `--clamp` | 1.5 | *pellett*: ceiling on the log-ratio. Without it this reached 10.9 — a factor of 57 000 |
| `--min-conf` | 0.35 | *pellett*: how much of the blur window must be real data. Higher suppresses edge artefacts |
| `--nbin` `--smooth` | 700 / 15 | *nrgf*: radial binning of μ(r) and σ(r) |

### background and geometry

| flag | default | |
|---|---|---|
| `--bg-order` | 1 | fit and subtract a frame-wide gradient before enhancing. **Keep at 1.** The data carries a gradient ~100% of the sky level, and NRGF measures against the whole annulus so it would amplify it. Order 2 fits 2.5× the sky level and starts absorbing real coronal asymmetry |
| `--mask-disc` | 1 | zero the lunar disc. The rungs disagree about where the limb is, so the merged edge is a blend of five boundaries |
| `--rmin` | 1.02 | inner radius for statistics, in disc radii |
| `--rmax` | auto | outer limit; default is the largest radius whose annulus still fits inside the frame |
| `--cx --cy --rdisc` | fitted | disc geometry, fitted on the input |

---

## Parameters — 04_merge.py

Combines the rungs into linear radiance. Little reason to change these.

| flag | default | |
|---|---|---|
| `--low-sigma` | 4.0 | noise floor in sky sigmas. **2 is the working value** — at 4 the 1/4000 rung contributes 0%, so the sharpest frame in the ladder is silently absent |
| `--rungs` | all five | restrict the merge, e.g. `--rungs ev-06,ev-03,ev+00` for an inner-corona product. `REF` falls back automatically and the envelope cache is keyed per rung-set |
| `--sat` | 0.15 | hard ceiling on any rung's usable signal |
| `--envelope` | `merge` | `long` uses the 1 s rung alone, as in Pellett's original recipe |
| `--norm-pct` | 99.99 | which percentile maps to 0.9. Needed because 32-bit FITS is read as [0,1] and outliers otherwise render the image black |
| `--rebuild-env` | — | ignore the cached envelope |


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
python3 analysis/04_merge.py --low-sigma 2 --tag base       # once

for a in 6 12 20 30; do
  python3 analysis/05_enhance.py out/merge/corona_linear_base.fit \
          --method pellett --angle $a --tag a$a
done

python3 analysis/tools/preview_fits.py out/merge
```

The merge is computed once and reused; only the enhancement is swept. Comparing
the two methods on identical input is the same shape:

```bash
for m in pellett nrgf; do
  python3 analysis/05_enhance.py out/merge/corona_linear_base.fit --method $m --tag $m
done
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

`record/checks/manifest.py` validates both.

---

## Where the numbers come from

`constants.py` is generated, not written. `python3 record/verify.py --update`
rebuilds it from `record/claims.json`. Two kinds of value reach it:

- **Extracted from the frames** — the bracket, each rung's exposure time,
  each rung's reference frame, the counts kept after exclusions, and the
  capture settings. These come from the manifest's EXIF columns, so the ladder
  in code cannot drift from the ladder that was shot.
- **Set by a decision** — `REJECT`, the stacking rejection, which D03 defines
  in its `sets:` block. A decision that fixes a constant is where that constant
  lives, so the code using it points back at the reasoning for it.

`frames.py`, `01_masters.py`, `02_stack.py`, `03_shifts.py` and `04_merge.py`
import from it rather than restating anything. The exposure times are what
scale each rung into common units in the merge, so a typo there would be a
silent photometric error rather than a crash.

`record/verify.py` regenerates the file and compares it against what is on
disk; a hand edit fails verification. What is *not* generated is anything that
is a judgement made in the course of the analysis and never written down as a
decision — `REF` in `04_merge.py`, the enhancement defaults. Those stay in the
script that uses them.

`capture/eclipse` is mode 555. It ran during totality; its contents are the
record of what the camera was told to do.

---

## Libraries and tools

| | |
|---|---|
| `constants.py` | generated from the claim registry — the ladder, exposures, references |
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
