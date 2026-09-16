# e05-flash-spectrum — analysis

A grating in front of a camcorder, recording continuously through totality. The
Sun's spectrum is dispersed across the sky; at second and third contact the
photospheric continuum vanishes for a few seconds and the chromosphere's
emission lines are left standing alone.

Run in order. Each step writes what the next one reads.

```
00_gain.py        sky patch -> per-frame gain          out/gain-<w>.json
01_geometry.py    where the spectrum is, and its tilt  measurements/spectrum-geometry.json
02_crop.py        deskew and cut to the band           out/cropped/
03_extract.py     collapse to one profile per frame    out/profiles-<w>.npy
04_calibrate.py   identify lines, fit pixel -> nm      measurements/wavelength-fit.json
renders/          figures, all read the .npy           out/figures/
```

`common.py` holds the paths, the two windows and the frame reader.

## Windows

Only twelve seconds of the 704 s recording are used: 351-357 s around second
contact and 453-459 s around third. Contact times are from
`measurements/clock.json`.

Each window spans the whole transition so that continuum, emission and corona
are all present.

Within each, a narrower **stack window** — 355.3-356.3 s and 453.8-455.2 s, set
in `renders/shared.py` — is averaged to build the spectrum that `lines.py`,
`flash.py` and `04_calibrate.py` work from. It is chosen by eye, where the
continuum has gone but the lines are still bright, and is a sampling choice
rather than a physical duration: the emission persists across the whole window,
as `timemap.png` shows.

## What the recording does not support

**The camera ran on auto-exposure.** A patch of sky holds a median of 82-95
from the first frame to the last, across a scene that changed by orders of
magnitude; noise in that same patch doubles during totality while its level
does not. Both are signatures of gain, not light. `00_gain.py` recovers the
relative gain from that patch and every profile is divided by it, which makes
frames within a window comparable. Absolute photometry is not recoverable.

Gain is quiet through second contact — 3% across the window — and active
through third, 18%, as the camera responds to the returning photosphere.

**The crop, not the sensor, set the spectral coverage.** `01_geometry.py`
finds the axis by selecting columns whose peak clears six times the noise,
which measures how bright the CONTINUUM is, not how far the spectrum reaches.
Sizing the crop from that made the continuum's edge the limit of everything
downstream. The crop now runs 60 px past H-alpha and 200 px past the fitted
blue end, reaching about 360 nm; the sensor is 1920 px wide and holds a second
order besides, so nothing here was ever limited by the frame.

**The continuum saturates.** 101 frames at C2 and 109 at C3 reach full scale
and carry no usable intensity. They are marked in `out/profiles-<w>.json` and
dropped from the light curves. The interval lost this way is the one in which
the lines fade fastest, which is why no differential decay is measured here.

**Chroma is subsampled.** The recording is yuv420p, so colour is half
resolution while luma is full. Every measurement is made on luma; colour is
carried separately, for display only.

## Numbers chosen by eye

- the two windows, wide enough to bracket each transition
- the stack windows, where the continuum has gone but the lines remain
- `PAD_X` and `HALF_Y` in `02_crop.py`, the margins of the band
- the smoothing length in `renders/curves.py`, 0.3 s

Everything else is measured: the tilt, the line positions, the dispersion, the
gain curve.

## Results

The spectrum is tilted 4.47 degrees and the grating does not move: the two
windows agree to 0.02 degrees. Fits are good to 0.13 and 0.20 px against a
spectrum four pixels thick.

Seven further catalogue lines fall inside the crop and none is detected. Their
significance at the predicted position is measured and recorded anyway, in
`wavelength-fit.json` and on `lines.png`, because "measured and absent" and
"never covered" are different statements and the earlier crop made several of
these the second while appearing to be the first. The strongest is magnesium b
at 3.5 and 3.1 sigma across the two windows -- suggestive, not a detection.
Sodium D cannot be separated from helium D3: they are 1.7 nm apart, three
pixels here, so a measurement at sodium's position simply re-measures D3.

Three lines are detected at 20-60 sigma. Their spacing identifies them without
reference to any zero point: taking the outer two as hydrogen alpha and beta
puts the middle one at 587.6 nm, helium D3, to within the fit's own scatter.
Sodium D, the other candidate at that colour, is 1.4 nm away and is a
photospheric absorption line rather than a chromospheric emission one.

| | C2 | C3 |
|---|---|---|
| dispersion | -0.55407 nm/px | -0.553589 nm/px |
| max residual | 0.212 nm | 0.031 nm |
| noise | 6.33 | 9.06 |

The two windows are independent measurements of the same instrument and agree
to 0.09%.

## Figures

`timemap.png` maps flux to colour as `asinh(flux / sigma)`, monotone over the
whole real line so nothing is clipped and the negatives that background
subtraction produces are representable. One sigma and one colour range serve
both panels: scaling them separately made the two look comparable when they
were not, which is the comparison the figure most invites. The flux has no
physical unit -- summed column values from an 8-bit recording divided by the
gain curve -- so relative to the noise is the only honest scale, and the
colourbar states what the noise is.

| | |
|---|---|
| `flash.png` | the spectrum as an image; each line is an arc, being a picture of the uncovered crescent |
| `lines.png` | intensity against wavelength, lines labelled with their detection significance |
| `timemap.png` | time against wavelength — continuum fading while the lines persist |
| `curves.png` | per-line flux through each contact |
