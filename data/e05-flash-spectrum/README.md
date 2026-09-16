# e05-flash-spectrum — data

Flash spectrum at second and third contact, 12 August 2026. A Panasonic
camcorder behind a diffraction grating, recording continuously through
totality. The Sun's spectrum is dispersed across the sky; for a few seconds at
each contact the photospheric continuum vanishes and the chromosphere's
emission lines stand alone.

## Contents

```
raw/video/S1120002.MP4   3.7 GB   the whole recording, 704 s
MANIFEST.csv                      one row — read this first
```

```
1920x1080, 50 fps, h264 at 45 Mbit/s, yuv420p, limited range, bt709
```

## Times

The camera clock ran **168 ± 2 s behind** real time. `timestamp_camera` is the
untouched container value, `timestamp_true` adds the correction.

Within the recording, second contact is at **353 s** and third at **457 s**,
located from the spectrum's own brightness step. The two give the recording
start independently and agree: their separation is 104 s against a predicted
totality of 102 s. Working in video seconds avoids the correction entirely, and
the analysis does so.

## Calibration

None, and none is possible. There are no darks, flats or bias frames for this
camera, and a consumer camcorder applies its own gamma and colour processing.
The analysis is built on line positions and relative intensities, neither of
which needs a calibrated scale.

## Known issues

- **The camera ran on auto-exposure.** A patch of sky holds a median of 82-95
  from the first frame to the last, across a scene that changed by orders of
  magnitude, and noise in that patch doubles during totality while its level
  does not. Brightness in this file is therefore not a measure of anything
  outside it. The gain can be recovered relative to a patch of sky, which is
  what `analysis/00_gain.py` does; absolute photometry cannot.
- **The continuum saturates at both contacts.** Roughly two seconds either side
  of each contact are clipped at full scale and carry no intensity. This is the
  interval in which the lines fade fastest, so no differential decay between
  species is measurable from this recording.

## Notes

None of this prevents using the data.

- **Colour is half resolution.** The recording is yuv420p: luma is full
  resolution, chroma is subsampled 2x2. Measure on luma.
- **The mount was stationary**, so the Sun drifts through the frame — about 90 px
  between the two contacts. Geometry is fitted per contact, not once.
- **The spectrum is thin**, four pixels across and a few hundred long, tilted
  4.47 degrees. It occupies a small part of a large frame.
- **Only about twelve seconds matter** of the 704 recorded. The rest is the
  partial phases, which are correctly exposed but show only a continuum.
