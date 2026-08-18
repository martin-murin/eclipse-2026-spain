# e07a-corona-hdr — data

Solar corona during totality, 12 August 2026. Sony A7R III + Tamron 150-500 mm
at 500 mm, on a tracked mount. Frames are uncompressed 14-bit ARW.

## Contents

```
raw/lights/       60   the corona itself
raw/darks/        60   matched to the lights
raw/flats/        33   twilight sky
raw/flat-darks/   28   matched to the flats
raw/bias/         16
jpeg/            197   previews, one per raw file (downscaled -- see below)
MANIFEST.csv           one row per frame — read this first
```

## How the lights are structured

The camera fired a 5-frame exposure bracket 12 times. **One burst = 5 frames =
one complete HDR set**, spanning 12 EV:

| rung | shutter | ev_offset |
|---|---|---|
| 1 | 1/4000 | −6 |
| 2 | 1/500 | −3 |
| 3 | 1/60 | 0 |
| 4 | 1/8 | +3 |
| 5 | 1s | +6 |

All at **f/8, ISO 400, 500 mm**. The `burst` and `rung` columns in the manifest
carry this, so you can group frames without inferring anything from timestamps.

Two different groupings are useful and both are supported by the manifest:
group **by `burst`** to merge each 5-frame set into one HDR image (12 results),
or **by `ev_offset`** to stack the 12 frames at each exposure (5 results).

## MANIFEST.csv — the columns

One row per frame, 22 columns, in three groups.

**Measured** — read from the file, and verified against it by
`record/verify/check_manifest.py`:

| | |
|---|---|
| `file` | path relative to this directory |
| `frame_type` | light / dark / flat / flat_dark / bias |
| `shutter_s` `aperture` `iso` `focal_mm` | from EXIF |
| `camera` | EXIF model string, e.g. `ILCE-7RM3` |
| `timestamp_camera` | EXIF capture time, uncorrected |
| `bytes` | file size |

**Structural** — how the capture was organised. Not verifiable from a file,
but not a judgement either:

| | |
|---|---|
| `experiment` `session` `source` | provenance |
| `burst` | which of the 12 bracket firings. The shared clock across rungs: burst N is the same moment in every rung, which is how frames are matched between them |
| `rung` `ev_offset` | position in the 5-frame bracket |
| `shutter` | the human-readable form, e.g. `1/60` |
| `timestamp_true` `clock_offset_s` | corrected time where the offset is known; blank where it is not |

**Chosen** — human judgement. Nothing in the files could confirm or deny these,
and they are the part of this dataset that could not be reconstructed:

| | |
|---|---|
| `exclude` | true = drop this frame everywhere. Set after inspecting frames at full resolution |
| `reference` | true = the frame the rung was aligned against. Exactly one per rung, chosen by eye as the sharpest. This matters: an arbitrary choice produced a visible ring artefact in the merged result on two rungs |
| `exclude_reason` `notes` | free text |

`check_manifest.py` validates the measured columns against EXIF, and checks the
chosen ones for self-consistency — one reference per rung, references on lights
only, never both reference and excluded, booleans spelled `true`/`false`.


## Calibration pairing

| lights | use |
|---|---|
| any | `darks/` — same 12×5 bracket, same f/8 / ISO 400, shot 27 min later |
| flats | `flat-darks/` — 1/80, ISO 400, cap on |
| — | `bias/` — 1/8000, ISO 400 |

Darks were captured the same evening, so sensor temperature is close. Flats are
twilight sky at the same f/8 and 500 mm as the lights.

## Known issues

- **Flats are on the bright side** (~0.85 mean in the preview JPEGs, a few
  hundredths of a percent of pixels clipped). Usable, but not ideally exposed.
- **`flat-darks/` and the ISO 100 bias were shot on 15 August**, three days
  after the event. Fine for these frame types — bias and very short darks are
  temperature-insensitive — but note the date gap.
- **Camera clock.** It ran ~135 s behind real time on 12 August, and drifted
  further before the 15th. `timestamp_camera` is the untouched EXIF value;
  `timestamp_true` carries the correction where it is known and is **blank
  where it is not**. Nothing in the RAW files has been modified.

## About `jpeg/`

**Previews, not data.** Downscaled and re-compressed so the set stays browsable:
lights and flats at 3000px q88, darks/flat-darks/bias at 1600px q82. That takes
the whole set from 3.9 GB to ~136 MB with no loss that matters for looking at a
frame -- a dark frame is almost pure noise, and noise is what JPEG compresses
worst, so full-resolution previews of it cost 49 MB each to show nothing.

Nothing downstream should read these. Delete them freely; regenerate with:

```
method/lib/raw2preview.sh data/<experiment>
```

The RAWs are the data and are never touched.

## Verifying

```
python3 record/verify/check_manifest.py data/e07a-corona-hdr
```

Checks every listed file exists, sizes match, EXIF matches the manifest, and no
file on disk is missing from it. Needs nothing but Python.
