# e06-timelapse — data

The eclipse from wide angle, 12 August 2026. Canon EOS 1200D at 18 mm, f/8, on
a fixed tripod behind a solar filter, from 19:13 to 21:16 — first contact
through totality to sunset.

The name is inherited and is misleading: this is not a fixed-cadence timelapse.

## Contents

```
raw/lights/   54   IMG_0584 - IMG_0637, CR2 — the data
jpeg/         54   previews, regenerated from the raws — not data
MANIFEST.csv       one row per frame — read this first
```

## How the sequence is structured

| | | |
|---|---|---|
| 19:34 - 20:27 | every ~305 s | filtered, constant EV 16 |
| 20:30 - 20:32 | every 4-25 s | filter off, EV 16 down to 6 |
| 20:37 - 20:57 | every ~305 s | filtered, EV 16 |
| 21:02 - 21:16 | irregular | camera repointed, filter off, sunset |

A five-minute cadence through the partial phases, an exposure ladder across
totality, then a separate hand-held sunset sequence. Exposure spans ten stops
overall: ISO 100 to 6400, 1/2000 s to 30 s.

## Times

The camera clock ran **52 ± 8 s behind** real time. `timestamp_camera` is the
untouched EXIF value, `timestamp_true` adds the correction.

## Calibration

None. No darks, flats or bias frames were recorded for this camera.

## Known issues

- **The solar filter was on for most of the sequence**, so those frames record
  the Sun and nothing else — the sky reads zero above the black level and no
  landscape is visible. Sky brightness is measurable only in the intervals
  where the filter was off.
- **The camera was repointed at about 21:02** for the sunset sequence. Frames
  from then on do not share the pointing of everything before them, and cannot
  be combined with them without solving for the new orientation.
- **Three of the sunset frames are clipped** in the sky. The longest is 30 s.

## Notes

None of this prevents using the data.

- **The camera did not move from 19:34 to 20:57.** Measured, not assumed: the
  Sun follows one smooth path across those 27 frames to within 3 px. This is
  what makes a single-frame composite possible without any registration.
- **`IMG_0611` is the useful base plate** — one second at mid-totality with the
  filter off, holding the corona, the landscape and the twilight together at
  the same pointing as the whole filtered sequence.
- **The Sun is small.** At 18 mm on this sensor the disc is about 25 px across
  in a 3000 px frame.
- **The raws are linear**, which is what makes photometry across a ten-stop
  exposure range possible at all.
- **The JPEGs are previews, not camera output.** `method/lib/raw2preview.sh`
  makes them from the raws with ImageMagick: downscaled to 3000 px, chroma
  subsampled, no EXIF, and carrying a rendering floor where the sensor recorded
  nothing. Use them to look at, not to measure.
