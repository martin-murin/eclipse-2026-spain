# e07b-beads-a7r3 — data

Baily's beads at third contact, 12 August 2026. Same camera and lens as
e07a-corona-hdr (Sony A7R III, Tamron at 500 mm), different settings.

## Contents

```
raw/lights/   37   the bead sequence
raw/bias/     26
jpeg/         63   previews, one per raw file (downscaled -- see below)
MANIFEST.csv       one row per frame — read this first
```

## How the sequence is structured

One continuous burst, **all frames at the same exposure** — 1/4000, f/8,
**ISO 100**, 500 mm — so the beads can be compared frame to frame as they appear
and merge. 37 frames at a constant 222 ms interval, ~8 s spanning third contact.

The even interval is the property the sequence depends on: it makes the set
usable as an animation and as a timing measurement. It came from choosing the
slowest continuous drive rate rather than the fastest, so the camera's buffer
could sustain one rate for the whole burst instead of throttling partway.

There is no exposure bracket, so `rung` is simply the position in the sequence,
1 to 37, and `ev_offset` is blank throughout.

## MANIFEST.csv — the columns

One row per frame, 21 columns. Most are EXIF — `file`, `frame_type`, `shutter`,
`shutter_s`, `aperture`, `iso`, `focal_mm`, `camera`, `timestamp_camera`,
`bytes` — read from the files and verified against them by
`record/checks/manifest.py`.

The rest: `burst` is 1 throughout (one burst), `rung` is position in the
sequence, `exclude` is false throughout (no frame was dropped), and
`timestamp_true` carries the corrected time where the offset is known — every
light, none of the bias.

Unlike e07a there is no `reference` column: nothing here is stacked, so no frame
is a registration reference.

## Calibration

| | |
|---|---|
| **darks** | not needed. At 1/4000 s dark current contributes far less than the read noise the bias already carries, so `bias/` serves as the dark. It is ISO 100, matching the lights |
| **flats** | from `../e07a-corona-hdr/raw/flats/` |
| **flat-darks** | from `../e07a-corona-hdr/raw/flat-darks/` |

The borrowed flats are valid: same lens, same **f/8**, same **500 mm**, same
session. They are ISO 400 while these lights are ISO 100, which is immaterial — a
flat measures the optical response and is normalised during calibration, provided
it is paired with its own flat-darks, which it is.

They are not duplicated here, to avoid two copies drifting apart. A packaged
release ships the finished `master_flat` rather than the raw flats, together with
this sequence's `master_bias` — those two are the whole calibration set for these
frames. Masters are CFA: calibrate first, debayer second.

## Known issues

- **Camera clock ran 135.8 ± 0.5 s behind real time**, measured from this
  sequence: it spans third contact, which is predicted independently from the
  site coordinates (F16). `timestamp_camera` is the untouched EXIF value;
  `timestamp_true` adds the correction. The bias frames were shot three days
  later with an unmeasured offset, so theirs is blank.

## Notes on the sequence

None of this affects using the data. It is written down so that the numbers are
not a surprise, not because anything needs fixing.

- **Nothing clips.** The exposure is ~2 stops under an estimate for the
  photosphere, deliberately — clipped highlights are unrecoverable, underexposed
  ones are not. The brightest frame peaks at 0.30 of full scale, leaving about
  1.7 stops unused, so every bead sits on the linear part of the response. Expect
  to lift these in processing.
- **All 37 lights are included.** Nothing was dropped; `exclude` is false
  throughout.
- **Hot pixels are not repaired.** Cosmetic correction keyed to a dark is
  unavailable without a dark. Across 37 frames of one scene they are easy to
  identify by eye — they do not move while everything else does.
- **The bias was shot on 15 August**, three days after the event, at ISO 100 and
  1/8000. Bias is temperature-insensitive, so the gap does not matter.

## About `jpeg/`

Previews, not data — downscaled and recompressed so the set stays browsable
(69 MB against 5.1 GB of RAW). Nothing downstream reads them. Delete freely;
regenerate with `method/lib/raw2preview.sh data/<experiment>`.

## Verifying

`python3 record/checks/manifest.py data/e07b-beads-a7r3`
