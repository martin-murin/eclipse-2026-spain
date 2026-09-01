# analysis — corona HDR

Fully scripted, no GUI.

**`01`–`05` are a chain**: each one eats the previous one's output, and they run
in order. Everything else hangs off that chain and does not.

```bash
python3 analysis/01_masters.py                       # ~5 min   once
python3 analysis/02_stack.py                         # ~10 min  when frames change
python3 analysis/03_shifts.py                        # ~30 s    when stacks change
python3 analysis/04_merge.py --low-sigma 2 --tag all # ~2 min   combine exposures
python3 analysis/05_enhance.py out/merged/all.fit \
        --method pellett --blend 0.5                 # ~1 min   reveal structure
```

Step 5 is re-run repeatedly while tuning; 04 rarely changes and 01-03 almost
never. Every output carries a `.params.txt` recording the values that produced
it, so any version is reproducible.

```
data/raw ──01──▶ out/masters/                          master dark / flat / bias
         ──02──▶ out/stacked/<rung>.fit                one per rung, linear
         ──03──▶ out/shifts.json                       cross-rung alignment
         ──04──▶ out/merged/<tag>.fit                  linear radiance
         ──05──▶ out/enhanced/<tag>/<method>_<...>.fit  structure revealed
```

`out/` is ordered by processing stage, and the boundary that matters is between
`merged` and `enhanced`: everything up to and including a merge is
photometrically linear, and an enhancement applies a spatially varying gain, so
it is not. `final/` is editing space — stretched, taken into GIMP, hand-tuned.
`figures/` holds measured figures, regenerated and never hand-edited.

The split matters: **04 decides which exposure to believe at each pixel; 05
decides what to show.** Keeping them apart means the enhancement can be re-run
against a fixed, physically meaningful merge, and two enhancement methods can be
compared on identical input.

## Directory layout

| | |
|---|---|
| `01_`–`05_` | the chain. A number means order matters |
| `renders/` | leaf products hanging off the chain — figures, panels. Independent of each other |
| `tools/` | utilities, run by hand when something needs checking |
| bare names | importable modules: `frames`, `align`, `discfit`, `fitsio`, `siril`, `constants` |

Nothing in `renders/` is numbered, because nothing in it is sequential. They
read different stages — `ladder.py` reads `stacked/`, `profile.py` reads
`merged/`, `earth_scale.py` reads `final/` — so numbering them would imply a
dependency order that is not only absent but backwards.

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
| `nrgf` | normalizing radial graded filter: `(I − μ(r)) / σ(r)` per annulus. Dividing by σ removes the *contrast* falloff as well as the brightness falloff, so faint outer structure is equalised too. The default |
| `pellett` | tangential unsharp masking: blur around the disc at constant radius, take the log-ratio. Radial structure survives because the smoothing never crosses radii. Gives the best streamer detail |
| `ls` | Larson–Sekanina: `2·I(r,θ) − I(r,θ−δ) − I(r,θ+δ)`, a band-pass against two rotated copies where Pellett removes a low-pass. Converges on Pellett at small δ, and in practice `ls --angle 2` and `pellett --angle 6` are near indistinguishable |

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
| `--angle` | 12.0 | *pellett*: tangential blur width in degrees. The main aesthetic knob, useful range 6–30. *ls*: the rotation δ, where useful values are much smaller |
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
| `--mask-disc` | 0 | zero the disc out to this fraction of the fitted radius. `0.985` is what the `_masked` products use |
| `--wsmooth` | 12 | smoothing of the per-rung weight map, in pixels. Blurring the weights rather than the data softens the handover between rungs without softening the image |
| `--nominal-ratios` | — | use the EXIF exposure ratios instead of the ratios measured between overlapping rungs. Measured is the default because it reduced the inner-corona handover artefact by 25% |
| `--set-scale` | — | write `out/merged/scale.txt`, fixing one photometric scale that later merges are held to, so separate products stay comparable |
| `--norm-pct` | 99.99 | which percentile maps to 0.9. Needed because 32-bit FITS is read as [0,1] and outliers otherwise render the image black |
| `--envelope` | `merge` | `long` uses the 1 s rung alone, as in Pellett's original recipe |
| `--rebuild-env` | — | ignore the cached envelope |

## The other steps

**`02_stack.py`** — calibrate, align and stack one rung.

```bash
python3 analysis/02_stack.py                # all five
python3 analysis/02_stack.py ev+00 ev+06    # named rungs only
python3 analysis/02_stack.py --keep         # keep scratch frames for inspection
```

**`03_shifts.py`** — cross-rung alignment into `out/shifts.json`.

```bash
python3 analysis/03_shifts.py                    # measure
python3 analysis/03_shifts.py --ref ev+03        # different reference rung
python3 analysis/03_shifts.py --from-siril       # adopt a manual Siril registration instead
```

`shifts.json` holds five integer pairs — readable, diffable, and editable by
hand if a measurement looks wrong.

**`01_masters.py`** takes no options. Flat-dark → flat → five darks → bias.

---

## renders/

Leaf products. Each reads one stage and writes to `out/`; none depends on
another, and they can be run in any order or not at all.

```bash
python3 analysis/renders/profile.py                     # out/figures/radial-profile.png
python3 analysis/renders/ladder.py                      # out/figures/exposure-ladder.png
python3 analysis/renders/earth_scale.py                 # out/figures/corona-earth-scale.png
python3 analysis/renders/earth_scale.py --preset prominence
```

| | reads | |
|---|---|---|
| `profile.py` | `merged/` | coronal brightness against radius, with the azimuthal spread. Refuses an enhanced file — a radius-varying gain would make it describe the filter, not the corona. Marks where the profile stops being corona and becomes sky |
| `ladder.py` | `stacked/` | the five rungs on one common display scale and again each on its own, which is the argument for why five were needed |
| `earth_scale.py` | `final/` | Earth drawn to scale against the corona or the prominence. Re-fits the disc per file rather than trusting the recorded radius, and refuses to draw if the radius disagrees — a resize would silently make the scale bar wrong |

---

## Example: sweeping the main knob

```bash
python3 analysis/04_merge.py --low-sigma 2 --tag all       # once

for a in 6 12 20 30; do
  python3 analysis/05_enhance.py out/merged/all.fit \
          --method pellett --angle $a --tag a$a
done

python3 analysis/tools/preview_fits.py out/enhanced/all --stretch
```

The merge is computed once and reused; only the enhancement is swept. Comparing
the methods on identical input is the same shape:

```bash
for m in pellett nrgf ls; do
  python3 analysis/05_enhance.py out/merged/all.fit --method $m --tag $m
done
```

Stretching is deliberately not automated. The merge output is linear; the final
tone is set by hand in Siril and GIMP, and lives in `out/final/`.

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
| `tools/preview_fits.py DIR` | a JPEG beside every FITS. `--linear` renders as-is, `--stretch` autostretches; the argument is the instruction. It does not guess — an earlier version classified linear vs stretched from pixel statistics and autostretched already-stretched files, lifting sky and noise 11× |
| `tools/plot_disc_fit.py` | disc fits with overlays. `--raw` shows them unaligned. The independent check on alignment; a correlation method cannot grade itself |
| `tools/export_rungs.py` | each rung stack to a JPEG on a consistent stretch |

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
