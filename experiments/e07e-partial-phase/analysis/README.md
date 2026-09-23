# e07e-partial-phase — analysis

```
01_calibrate.py   dark and flat, from e07a's masters   out/calibrated/<rung>.fit
02_merge.py       register and combine                 out/merged.fit
renders/crescent.py                                    out/figures/
common.py         paths and the manifest
```

## Calibration

The dark is chosen by ISO, not by name. The 20:29 bracket is ISO 400 and takes
`e07a`'s dark masters, one per rung. `DSC07042` is ISO 100 and takes `e07b`'s
bias instead: a dark carries an ISO-dependent offset, and at 1/1000 s there is
no meaningful dark current for it to carry as well, so bias is the dark. All
four share `e07a`'s flat, which is normalised and therefore ISO-free.

`DSC07362` is ISO 1000 and gets no dark at all — nothing was shot at that ISO,
and the frame sits far enough above the noise floor that the pedestal does not
matter. `dark_for()` returns None and the reason is printed.

The masters are CFA, so calibration runs on the mosaic and debayering follows.

## Orientation

Siril writes FITS bottom-up, so its arrays are upside down relative to the
frame as shot. `common.load()` flips on read, at the one point where Siril's
output enters the pipeline. Doing it per-render is what went wrong first: every
figure here was produced upside down and it took a landscape to make it
obvious, because a crescent and a disc both look plausible either way.

Two things about Siril 1.4 are worth recording. `convert light` produces a
sequence named `light_`, not `light`. And sequence calibration will not accept a
one-frame sequence at all — it finds the sequence, reads its reference HDU, then
frees it as invalid. `calibrate_single` is the command for a bracket like this.
`e07a`'s `02_stack.py` still passes the bare sequence name and would need the
first of those fixes to run against this version.

## Registration, and how it is checked

Alignment is cross-correlation on luminance, reusing `e07a`'s `align`. That
cannot grade itself: the shift was chosen to maximise correlation, so a
correlation residual is circular evidence.

The independent check is geometric. A circle is fitted to the **outer** edge of
the crescent — the solar limb, whose apparent radius is fixed across the ten
seconds the bracket spans — and the fitted centres compared. The inner edge is
the Moon and moves, so it is deliberately not used.

| | |
|---|---|
| limb centres agree to | 0.13 px in x, 3.24 px in y |
| fitted radii agree to | 0.50 per cent, around 482 px |

Recorded in `measurements/registration.json`.

## The merge

Each frame is divided by its own exposure time, putting all three on one
radiance scale, and they are combined with weights proportional to exposure.
That weighting is correct only because nothing is saturated: a longer exposure
collected more photons and its value is better determined, with no ceiling to
work around.

**The merge buys signal-to-noise, not dynamic range.** The longest rung reaches
about 5 per cent of full scale, so no part of the bracket clips and no rung
holds information another lacks. Measured in a fixed aperture, ev−03 and ev+00
agree on total radiance to 2.8 per cent; ev−06 falls 29 per cent short, which is
the short exposure losing the faint cusps into its noise floor rather than a
real change in the crescent.

That last number is the argument for having merged at all: the cusps exist in
the long frames and are absent from the short one.

## Renders

`crescent-neutral.png` keeps the channel ratios calibration produced.
`crescent-warm.png` applies a warm tint, which is the convention for a filtered
solar image and is a choice, not a measurement.

`sunspots.py` works on `DSC07042` and writes three:

| | |
|---|---|
| `firstbite.png` | the disc as it looks, warm-tinted from luminance |
| `firstbite-flattened.png` | limb darkening divided out — each radius normalised by its own azimuthal median, so only what varies with angle survives |
| `sunspot-detail.png` | the largest group, with Earth drawn to scale beside it |

Flattening is what makes the spots readable. Against the raw disc the eye
follows the limb-darkening gradient instead of the spots, and the ones nearer
the edge are lost in it entirely.

`sunset.py` works on `DSC07362` and writes `sunset.png` and `sunset.jpg`. It is
aesthetic work and takes no measurement.

White balance is **[1.85, 1.00, 1.10]**, arrived at from the camera's daylight
multipliers of [2.15, 1.00, 1.55]. Daylight is the right starting point because
it corrects the colour filter array rather than the scene, but 5500 K
over-corrects blue for light that has crossed this many airmasses and the frame
renders purple; red then came down to 1.85 because the result was still too
warm to look at. Neutralising something in the frame instead was tried first
and is worse: forcing a patch of distant land to grey threw the whole sky
green, because that land is lit by red light and making it neutral subtracts
the sunset.

Tone is an asinh curve — near-linear in the shadows, compressive at the top —
because a single gamma either crushes the land or flattens the disc.

Local contrast carries the landscape. It is hazy, and haze is not a global
problem: the land occupies a narrow band of tone, and steepening the whole
range only drives it darker, which an S-curve was tried and rejected for.
Subtracting a large-radius blur (sigma 50 px) restores contrast inside that
band. Luminance is capped at its 85th percentile before that blur, which keeps
the Sun out of the local mean — uncapped, the disc drags the mean up across a
wide radius and paints a black halo around the crescent.

Groups are found on the flattened disc, and any region touching the outer disc
is discarded — the Moon's bite is dark too, and it is contiguous with the limb
where a spot is not.
