# e07b-beads-a7r3 — data

Baily's beads at third contact, 12 August 2026. Same camera and lens as
e07a-corona-hdr (Sony A7R III, Tamron at 500 mm), different settings.

## Contents

```
raw/lights/   37   the bead sequence
raw/bias/     26
jpeg/         63   previews, one per raw file (downscaled -- see below)
MANIFEST.csv       one row per frame
```

## Structure

One continuous burst, **all frames at the same exposure** — 1/4000, f/8,
**ISO 100**, 500 mm — deliberately, so the beads can be compared frame to frame
as they appear and merge. Roughly 5 fps over ~8 seconds.

There is no exposure bracket here, so `ev_offset` is blank throughout and
`rung` is simply the position in the sequence.

## Calibration — read this

| | |
|---|---|
| **darks** | **not needed.** At 1/4000 dark current is negligible, so `bias/` serves as the dark. The bias here is ISO 100, matching the lights. |
| **flats** | **borrowed from `../e07a-corona-hdr/raw/flats/`** |
| **flat-darks** | **borrowed from `../e07a-corona-hdr/raw/flat-darks/`** |

The borrowed flats are valid: same lens, same **f/8**, same **500 mm**, same
session. They are ISO 400 while these lights are ISO 100 — that is fine, since a
flat measures the optical response and is normalised during calibration, as long
as it is paired with its own flat-darks (which it is).

They are **not duplicated here** to avoid two copies drifting apart. A packaged
release materialises the copy so this folder stands alone.

## Known issues

- **Exposure is ~2 stops darker than the estimate for the photosphere.** That
  was deliberate: clipped highlights are unrecoverable, underexposed bright
  objects are not. Expect to lift these in processing.
- The brightest instant of the diamond ring is likely clipped regardless. Normal
  for this subject.
- **Camera clock** ran ~135 s behind on 12 August; the 15 August bias frames have
  a larger, unmeasured offset. See `timestamp_true` — blank means unknown.

## About `jpeg/`

**Previews, not data.** Downscaled and re-compressed so the set stays browsable:
lights and flats at 3000px q88, darks/flat-darks/bias at 1600px q82. That takes
the whole set from 1.35 GB to ~68 MB with no loss that matters for looking at a
frame -- a dark frame is almost pure noise, and noise is what JPEG compresses
worst, so full-resolution previews of it cost 49 MB each to show nothing.

Nothing downstream should read these. Delete them freely; regenerate with:

```
method/lib/raw2preview.sh data/<experiment>
```

The RAWs are the data and are never touched.

## Verifying

```
python3 record/verify/check_manifest.py data/e07b-beads-a7r3
```
