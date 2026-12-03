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
05_lightcurve.py  contacts, and emission vs height     measurements/chromosphere.json
renders/          figures                              out/figures/
```

`common.py` holds the paths, the two windows and the frame reader.

## Windows

Two sets. The spectrum steps use twelve seconds: 351-357 s around second
contact and 453-459 s around third. `05_lightcurve.py` uses forty, 343-383 s and
427-467 s, long enough to reach the prominence floor on the chromospheric side;
they are kept separate because the stack windows below are frame indices into
the short ones.

**Contacts are at 354.92 and 456.38 s**, fitted in `05_lightcurve.py` from the
red continuum's disappearance and return. The first values, 353 and 457 s, were
read off the saturated continuum's peak, which starts falling while the
crescent is still substantial. They put totality at 104 s against 102
predicted; the continuum fit gives 101.5.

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
does not. Both are signatures of gain, not light. Absolute photometry is not
recoverable.

`00_gain.py` divides every profile by the sky patch's level, and that corrects
less than its name suggests. When auto-exposure works, it holds the patch
constant -- and then the gain change is invisible in it. What the level tracks
is the part the camera failed to compensate: 3% through C2, 18% through C3.

The patch's noise does carry the gain, since signal held flat while noise
rises is amplification. It is right at the coarse level -- partial phase against
totality, a factor of two -- and wrong at the few-per-cent level that a decay
fit needs. At 371.4 s the noise-derived gain steps 1.6 to 1.9 and stays there
while the sky level holds at 90-91 DN; a real 22% gain step would push that to
~97 DN in one frame, and the sky cannot dim to compensate in 20 ms. The codec's
rate control or the camera's noise reduction moves the noise without moving the
signal. `05_lightcurve.py` therefore does not correct for gain, and carries it
as a systematic instead.

**The crop, not the sensor, set the spectral coverage.** `01_geometry.py`
finds the axis by selecting columns whose peak clears six times the noise,
which measures how bright the CONTINUUM is, not how far the spectrum reaches.
Sizing the crop from that made the continuum's edge the limit of everything
downstream. The crop now runs 60 px past H-alpha and 200 px past the fitted
blue end, reaching about 360 nm; the sensor is 1920 px wide and holds a second
order besides, so nothing here was ever limited by the frame.

**The continuum saturates on the photospheric side only.** 101 frames at C2
and 109 at C3 reach full scale, all of them before C2 and after C3 -- where the
photosphere is still showing. The chromospheric side, after C2 and before C3,
is where the measurement lives, and there the continuum has gone and nothing
clips. He D3's baseline sits in the saturated zone before C2, and is clean
after it. An earlier version of this README said saturation hid the lines'
differential fading; it hid the photospheric side, which the measurement never
needed.

**Chroma is subsampled.** The recording is yuv420p, so colour is half
resolution while luma is full. Every measurement is made on luma; colour is
carried separately, for display only.

## Numbers chosen by eye

- the two windows, wide enough to bracket each transition
- the stack windows, where the continuum has gone but the lines remain
- `PAD_X` and `HALF_Y` in `02_crop.py`, the margins of the band
- the smoothing length in `renders/curves.py`, 0.3 s
- in `05_lightcurve.py`: the continuum band for timing contacts (665-690 nm),
  the fit range (600-6000 km) and the floor range (8000-11500 km), and the
  alternatives to both that the window ranges below come from

Everything else is measured: the tilt, the line positions, the dispersion, the
contacts, the limb speed, the scale heights.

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

The two windows are independent measurements of the same instrument, and their
dispersions differ by 0.09%.

## Chromospheric heights

After C2 the Moon's limb covers the chromosphere from its base upward; before
C3 it uncovers it from the top down. At time t from contact the limb stands at
h = v_r |t - C| above the photosphere, so each line's flux against h is a
profile of where that line is emitted.

**The limb speed is 431 km/s**, 0.587 arcsec/s, from the site's own recorded
circumstances in `e07a-corona-hdr/capture/settings.md`. The local magnitude
(1.0158) is the fraction of the Sun's diameter covered; together with totality
(102 s) it forces the site to be effectively central, and then the radial speed
at contact is the full relative speed, 4 (M - 1) R_sun / T. Two other routes
agree: the Moon's orbital speed at the distance its size implies, with the
parallax of the site's rotation at sunset, gives ~0.59 arcsec/s; the width of
the e07e crescent 26 s before C2 bounds it at <= 0.63.

It is not the mean lunar rate of 0.51 arcsec/s, 368 km/s. At a total eclipse
the Moon is by definition closer than average -- here 3.2% larger than the Sun --
and so faster across the sky.

For emissivity falling exponentially with height, the flux stays a pure
exponential in h: the visible arc at height h grows as sqrt(h - h_limb), and
that only rescales the amplitude. So two things that look like they should
matter do not:

- **the contact time** -- shifting t rescales the amplitude, not the scale height
- **lunar limb roughness** -- the limb's relief, about +/-1 arcsec or +/-735 km
  at the Sun, smears the height scale, but convolving an exponential with any
  kernel leaves its scale unchanged. It only flattens the profile near the
  limb, which the data shows below ~700 km and which is why fits start at 600

| scale height H | C3 | window range | C2 | window range |
|---|---|---|---|---|
| H-alpha | 1680 +/- 120 km | 1550-1750 | 1150 +/- 360 km | 840-1840 |
| H-beta | 1260 +/- 140 km | 1250-1350 | 690 +/- 150 km | 530-2920 |
| He D3 | 880 +/- 110 km | 660-920 | 880 +/- 240 km | 570-1230 |

The +/- is a bootstrap over 24-frame blocks, one group of pictures, since the
codec correlates frames within a GOP. The window range is H refitted with the
floor taken from 6000-8000, 6000-11500 or 9750-11500 km, and with the fit over
600-4000 or 1000-6000 km.

**C3 is the measurement.** Its window ranges sit within about one bootstrap
error, except D3 starting at 1000 km (660): all three lines flatten below
~700 km, where limb relief smears the height scale, and D3 falls fastest just
above it.

**C2 hydrogen is not.** The C2 flash is 4-8 times fainter in the recording --
auto-exposure still set for the crescent -- and the C2 H-alpha and H-beta floor
wanders by ~0.3 of the 600 km level between 4000 and 9000 km (364-376 s), well
outside the error bars (`heights.png`). Where the floor is taken then decides H:
H-beta runs anywhere from 530 to 2920 km. C2 He D3 has no such wander and agrees
with C3.

The ordering at C3 is physical. H-alpha is the most optically thick and is seen
highest; H-beta, the next Balmer line, is emitted lower; He D3 falls with the
shortest scale height of the three.

Systematics, beyond the statistical errors and window ranges:

- **gain** -- if auto-exposure lowered gain as the sky brightened before C3,
  which the sky level rising 83 -> 93 DN suggests, H is overestimated: by 0 to
  10% for a drift of 0 to 3%/s
- **limb speed** -- +/-3%, from the rounding of the recorded totality
- **floor** -- fitting it jointly rather than pinning it moves C3 H-alpha by 4%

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
| `curves.png` | per-line flux through each contact, over the short windows |
| `heights.png` | each line's emission against the height of the Moon's limb, in 250 km bins with error bars from the floor scatter, and the fitted exponentials; top row times the contacts from the continuum |

`curves.png` predates the light-curve work and covers too little of the
chromospheric side to show the lines separating -- the C2 window ended 2 s after
contact. `heights.png` is the figure that does.
