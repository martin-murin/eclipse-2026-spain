# e07b — Baily's beads

37 frames across third contact, at one exposure, as fast as the camera could
sustain it. Where e07a spends its dynamic range on the corona, this spends all
of it on the moment the Sun returns.

**12 August 2026, 20:31:46–20:31:54 CEST** — 8 seconds spanning C3 at 20:31:51.
Sony A7R III, 500 mm, f/8, **1/4000 s, ISO 100**, tripod.

## Shot by hand, so there is no capture log

Unlike e07a, no script drove this. The camera was set to continuous drive and
the shutter held down across third contact, which is why `logs/` does not exist
here and why the run appears in no capture-script log anywhere in the repo.
Flats and bias for the expedition were also shot by hand for the same reason.

The timing is therefore reconstructed rather than commanded: the camera clock
records whole seconds only, and it ran **135 s behind** real time on the day —
`timestamp_true` and `clock_offset_s` in the manifest carry the correction.

## Why drive rate Lo

The A7R III offers Lo / Mid / Hi / Hi+, and the fastest is the wrong choice.
Beads at C3 needed roughly 8 seconds of continuous shooting at a **constant**
interval. Hi or Hi+ fill the buffer partway through and then throttle to
card-write speed, so the frame interval changes mid-sequence. Lo sustains one
steady rate for the whole burst.

The result is 37 frames evenly spread over ~8 s, 222 ms apart. That even spacing
is what makes the sequence usable as an animation and as a measurement — every
timing figure here depends on it.

## Contents

| | |
|---|---|
| `data/` | symlink to `data/e07b-beads-a7r3/` — 37 lights, 26 bias, `MANIFEST.csv` |
| `analysis/` | `01`–`03` are a chain; `renders/` is not |
| `out/` | see below |

```
out/
  masters/            master bias
  calibrated/         the 37 lights, calibrated, linear
  processed/          one subdirectory per variant, each with params.txt
    default/            1200x900, the crop the video and montages use
    wide/               1800x1800, whole disc — what radial.py needs
  renders/            everything analysis/renders/ produces
    figures/  video/  montage/
  scratch/            Siril working dirs, deleted after each run
```

`out/renders/` mirrors `analysis/renders/` one-to-one. There is **no `final/`**
here, and that absence is informative: unlike e07a, nothing in this experiment
was finished by hand, so every file above rebuilds from `calibrated/`.

Variants of `processed/` are subdirectories rather than sibling directories,
because these are frame *sequences* — the renders glob a directory in order, so
frame names have to stay identical across variants and the crop cannot go in the
filename. It went in a sibling's name (`processed-wide/`) for a while, which put
a parameter value somewhere `params.txt` could not correct.

**The flat comes from e07a.** Same body, same lens, same f/8 at 500 mm, and
there was no time to shoot a second set. A flat is a map of the optics, so it
transfers as long as the optical configuration does — which the manifests
confirm it did. `analysis/frames.py` resolves it across the experiment boundary
rather than duplicating the file.

`siril.py` and `fitsio.py` are symlinks to e07a's copies, because neither knows
anything about an experiment. A third experiment needing them should move them
to `method/` rather than grow a third link.

## The pipeline

```bash
python3 analysis/01_calibrate.py    # master bias, then calibrate the 37 lights
python3 analysis/02_align.py        # measure the Moon in each frame -> shifts.json
python3 analysis/03_process.py      # align, crop, stretch, green-noise removal
```

`frames.py` is deliberately **not** e07a's. That one is built around the
exposure ladder — generated constants, grouping by rung, a reference frame per
rung. None of that exists here: one exposure, one burst, 37 frames.

### Alignment is the load-bearing step

The camera wandered **144 px horizontally and 129 px vertically**
(`beads.align.wander_x_px`, `beads.align.wander_y_px`) across the
8 seconds — wind on a long lens. Viewed as a sequence the beads jump around;
none of that motion is real.

Registration fits the **lunar disc**, not the beads, because the beads are the
thing being measured and must not be assumed stationary. The disc is invisible
to a naive fit at this exposure, but blurring by 8 px makes the limb tractable:
the fit lands on a mean radius of 505.6 px with a median deviation of 2.45 px
(`beads.disc_r_px`, `beads.disc_fit_dev_px`).
Shifts are measured once into `out/shifts.json` and applied on the fly, so no
resampled intermediate is ever stored.

## renders/

| | |
|---|---|
| `video.py` | the sequence at 1×, 0.5×, 0.25×. 25 fps, so real time is exact |
| `montage.py` | contact sheets — 6×4, and a 4×4 square |
| `radial.py` | the bead phases marching outward from a central eclipse, after Petr Horálek |
| `beadmap.py` | **the measurement**: limb brightness by position angle against time |

`beadmap.py` is the one that yields something the pictures cannot. Sampling each
frame on its own fitted disc gives brightness as a function of position angle
and time; the broad V in first-light is the Moon receding, and the residual
after removing it is the **lunar limb profile** — 518 ms rms of relief across
the 36° of limb where beads appeared, valleys revealing the Sun early and peaks
holding it back.

It is a relative profile, not one in kilometres: converting time to depth needs
the rate at which the Moon uncovers the Sun at each position angle, which needs
the ephemeris and the observer's position relative to the shadow axis.

## Related

- **e07a** — the corona, ending 29 s before this run starts. Source of the flat.
- **e07c** — these beads composited onto that corona, because neither
  experiment recorded both.
