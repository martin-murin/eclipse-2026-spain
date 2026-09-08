# Corona HDR — processing method

Combining a bracketed exposure sequence of a total solar eclipse into a single
image showing both limb detail and outer streamers. This is the method used for
the corona images in this repository, and is sufficient to reproduce comparable
results from equivalent data.

Applies to a multi-exposure corona sequence. A single-exposure subject — Baily's
beads, the diamond ring — needs neither the merge nor the enhancement and is not
covered here.

**Reproducibility.** Stages 1–5 are scripted and deterministic. Stages 6–7 are
performed by eye in Siril and GIMP. Parameter values given for those stages are
indicative: they place a reader in the right region of the parameter space, not
at a byte-identical result. The target is a visually equivalent image.

**Assumed.** Familiarity with darks, flats and stacking. Siril 1.4 and GIMP 2.10
or later. Python 3.10+, NumPy, SciPy, Pillow.

---

## 1 · Problem statement

The subject exceeds the dynamic range of any single exposure.

| region | relative brightness |
|---|---|
| photosphere | ~10⁶ × inner corona |
| inner corona, at the limb | 1 |
| outer corona, 2.67 R☉ | 1/81 |
| sky background beyond 2.67 R☉ | dominates |

A 14-bit sensor resolves ~10⁴:1 in a single frame. Recording limb detail and
outer streamers together therefore requires multiple exposures combined
post-hoc. Five exposures at 3 EV spacing were used, spanning 12 EV
(1/4000 s to 1 s at f/8, ISO 400).

Consequence for capture: the shortest rung records chromosphere and prominences
with no corona; the longest records outer streamers with the limb saturated.
Neither is a failed frame.

---

## 2 · Pipeline

```
raw frames
   │  01_masters      master dark per rung, master flat, master bias
   │  02_stack        calibrate, register, stack — one image per exposure
   │  03_shifts       cross-exposure registration
   │  04_merge        weighted combination → one linear image
   │  05_enhance      spatial filter → structure visible, no longer linear
   ├─────────────────────────────────────────── scripted, deterministic
   │  Siril           stretch: linear → displayable
   │  GIMP            composite, local adjustment, export
   └─────────────────────────────────────────── by eye
```

Stages 1–5 write a `.params.txt` sidecar recording every value used. Stage 6
writes its parameters into the FITS header. Stage 7 is recorded only as the
`.xcf` project.

---

## 3 · Calibration and stacking

`01_masters.py`, `02_stack.py`

| master | removes |
|---|---|
| dark | thermal signal and amplifier glow, per exposure time |
| flat | vignetting and per-pixel response |
| bias | read offset. Not applied here: the darks are exposure-matched and already contain it |

Darks must match the lights in exposure time and ISO. One master dark per bracket
rung is therefore required, not one per set.

**Flat spectral bias.** A flat divides the lights by the response it measured. A
flat exposed on blue twilight sky carries that colour, and its inverse appears in
every calibrated frame — here as a green cast, present in the per-rung stacks and
in everything derived from them. Correction is possible downstream (§6) but
belongs in the flat: either expose it neutrally or normalise the channels when
building the master.

**Registration.** Star-based registration is unavailable — the field is starless
at these exposures — so it is performed by cross-correlation against a reference
frame, over a centred rectangle covering a quarter of the frame: enough corona to
lock onto, no frame edges.

Use cross-correlation, not phase correlation. The two are often conflated. Phase
correlation whitens the spectrum, weighting every frequency equally including
noise, and on this subject it fails: fitted disc centres after alignment scatter
by ~17 px, against ~1 px for unwhitened cross-correlation.

Registration is required twice. Within a rung, frames drift by up to ~180 px
across the run. Between rungs, each stack is registered to its own reference and
the five therefore disagree with each other — by up to 22 px here — which is
measured once and applied during the merge rather than by writing a second set of
aligned frames.

An alternative, where the corona is too faint to correlate on, is to fit the
lunar disc directly: locate the limb along radial rays and fit a circle. On very
short exposures the limb is not tractable without first blurring the frame. Note
that the disc belongs to the Moon and the corona to the Sun, so registering on
one displaces the other; over a 68 s run the differential motion is small.

---

## 4 · Bracket merge

`04_merge.py`

Each pixel is a weighted mean of the rungs that carry usable signal there. A rung
is excluded where it is saturated, and down-weighted where it approaches the
noise floor:

- **saturation ceiling** — `--sat 0.15`, a hard limit on any rung's usable signal
- **noise floor** — `--low-sigma`, in units of sky sigma. 2 is the working value;
  at 4 the shortest rung contributes nothing and the sharpest frames in the
  ladder are silently absent
- **weight smoothing** — `--wsmooth 12` px. Applied to the weight map, not the
  image, so the transition between rungs is softened without softening detail

Before combination each rung is divided by its exposure to reach a common scale.

**Exposure ratios must be measured, not assumed.** A nominal 3 EV step is 8×; the
measured ratios deviate by −3% to +5% per step, accumulating to ~7% across the
ladder. The ratio is measurable directly in the range where two adjacent rungs
are both valid. Using nominal values instead leaves the rungs disagreeing where
their weights cross, which prints a faint ring at the handover radius.

The measurement requires sufficient overlap. Between the two shortest rungs only
~2800 px are simultaneously valid here, and the nominal value is used as a
fallback — reported at runtime.

A residual handover feature persists after this correction. It is avoided rather
than solved, in §7.

---

## 5 · Structure enhancement

`05_enhance.py`

A linear corona is unreadable: brightness falls by ~2 orders of magnitude over
the field, so any display range that holds the outer corona saturates the inner.
The filters below suppress the radial gradient while preserving azimuthal
structure. **Output is no longer photometrically linear** — gain varies per pixel
— and must not be used for measurement.

| method | expression | notes |
|---|---|---|
| `nrgf` | `[I(r,θ) − μ(r)] / σ(r)` | normalising radial graded filter. Dividing by σ removes the contrast falloff as well as the brightness falloff. Conservative; the default |
| `pellett` | `log[ I / blur_θ(I) ]`, clamped | tangential unsharp masking. Smoothing never crosses radii, so radial structure survives. Used for all finished products here |
| `ls` | `2I(r,θ) − I(r,θ−δ) − I(r,θ+δ)` | Larson–Sekanina. Converges on `pellett` as δ decreases; `ls --angle 2` and `pellett --angle 6` are indistinguishable on this data |

All three produce a signed field, which is recombined with the original
brightness as `out = I · exp(blend · tanh(field / soft))`. The gain is strictly
positive and bounded by `exp(±blend)`.

| parameter | effect | values used |
|---|---|---|
| `--angle` | tangential blur width, degrees. The main aesthetic control | 4–12 |
| `--blend` | strength of the applied field | 0.5–0.7 |
| `--soft` | field magnitude at which the response saturates. Lower is harder | 1.0–2.0 |
| `--bg-order` | frame-wide gradient removed before filtering. Keep at 1 | 1 |

Invalid regions: the lunar disc, where σ(r) collapses, and the frame corners,
where an annulus is mostly outside the image. Annuli are measured only while
complete and the profile is extrapolated beyond; without this, wedges appear
radiating from the centre.

---

## 6 · Stretch

Performed in Siril. Input is linear or near-linear; output is displayable.

**Generalised hyperbolic stretch (GHS)** was used for merged and enhanced
products:

| parameter | Siril term | definition |
|---|---|---|
| `pivot` | SP | input intensity left unchanged by the transform. Set at or slightly below sky level so the background is not lifted |
| `amount` | D | magnitude of the transform |
| `local` | b | concentration of the transform about the pivot. Negative values shift gain toward low intensities |

Indicative values, from the finished products:

| product | pivot | amount | local |
|---|---|---|---|
| full merge, Pellett-enhanced | 0.000–0.002 | 50–400 | −0.5 to −1.1 |
| full merge, unenhanced | 0.000–0.002 | 10–550 | −1.2 to +7 |
| fast-rung merge, enhanced | 0.000–0.002 | 50–250 | −1.0 to −2.0 |
| fast-rung merge, unenhanced | 0.000 | ~3200 | −1.6 |
| single frames (diamond ring) | 0.000–0.003 | ~55 | −0.3 to +0.3 |

`amount` scales inversely with the signal available: an enhanced full merge
needs of order 10², an unenhanced fast-rung merge of order 10³.

A **midtone transfer function** was used instead for the individual rung images,
being adequate where no enhancement precedes it: `mid` 0.001–0.04, `lo` 0.000, in
each case with `hi` 1.000. `mid` rises with exposure time.

**Green removal.** SCNR, average neutral, amount 1.00, applied at this stage to
all products except where prominence colour is the subject — the correction
reduces saturation in the chromosphere, which is substantially redder than the
corona. Products retaining the cast are suffixed `_green`.

**Failure mode.** The sky background rises above zero and per-pixel noise reaches
the amplitude of outer-corona structure. Detected by inspecting a background
region beyond 3 R☉ before accepting the stretch.

Applied values are written to the FITS header by Siril and are recoverable:

```bash
python3 method/lib/fits-history.py out/final/04-corona-pellett
```

---

## 7 · Compositing

Performed in GIMP. Two operations were used.

### Radial composite of two merges

A single five-rung merge carries a discontinuity at the radius where the longest
exposure hands over, a consequence of its saturation. Compositing two separately
merged products avoids it:

| layer | source |
|---|---|
| inner | merge of the three fastest rungs only — contains no long exposure, therefore no handover artefact in the inner corona |
| outer | full five-rung merge |

Both are enhanced and stretched independently before compositing, which is the
reason for the operation: it allows the inner and outer corona to be tuned
separately, which a single merge does not.

The layers are combined with a **layer mask**, not opacity. Opacity applies a
constant blend across the whole frame; the requirement here is a spatially
varying one, opaque within some radius and transparent beyond. A radial gradient
mask with a soft transition satisfies this.

The transition radius is the only free parameter and is set by eye, against two
criteria: retain the most structure from each layer, and eliminate the visible
discontinuity. It is not derived and will differ between datasets.

### Local adjustment

Curves and levels applied to regions rather than the whole frame — typically to
hold the inner corona while lifting the outer. No general prescription; judged
against the image.

---

## 8 · Verification

| check | method |
|---|---|
| stretch not overdriven | background beyond 3 R☉ remains near zero, noise below structure amplitude |
| no handover ring | inspect the inner corona for a closed contour at constant radius |
| enhancement artefacts | no wedges radiating from the disc centre; no rim at the limb |
| colour | corona neutral; chromosphere and prominences red |

Photometric measurement must be taken from a merged product, never an enhanced
one. In this dataset such measurement is valid to 2.67 R☉, beyond which residual
sky dominates.

---

## 9 · Export

| | |
|---|---|
| working master | 16-bit, retains editing headroom |
| distribution | 8-bit. Bit depth is not used by any display path; the same image is 180 MB at 16-bit and 28 MB at 8-bit |
| format | JPEG quality ≥ 95, no chroma subsampling, **unless** its error exceeds the image's own noise floor — then PNG |

The format test is per image and measurable: compare the JPEG against a lossless
export and against the local noise. Loss below the noise is undetectable; above
it, real structure is discarded. Cleaner images fail this test more readily,
since less noise remains to conceal the error. Here, three of seventeen exports
required PNG — all of them full merges, the deepest images in the set.

When comparing two exports, first confirm they are the same edit: heavily blur
the signed difference. Compression error averages to zero; an intervening
adjustment does not.

---

## 10 · Instrument-specific values

Transferable: the pipeline, the filters, the weighting scheme, the measured
exposure ratios approach, the format test.

Dataset-specific: the exposure ladder, all disc geometry, the merge thresholds,
every stretch parameter, the compositing radius.

Untested beyond this dataset: whether the residual handover feature is general or
particular to this bracket.
