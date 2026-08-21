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

Not all 60 survive inspection, and the rungs do not lose the same number, so
**match frames between rungs by `burst`, never by position in the list**.
`ladder.ev+03.frames_kept` is the thin one. The counts are not restated here —
they are re-derived from the `exclude` column on every `record/verify.py` run,
and a number copied into prose is a number that goes stale.

The capture window and the site's local circumstances are in
`experiments/e07a-corona-hdr/capture/settings.md`, not repeated here.

## MANIFEST.csv — the columns

One row per frame, 22 columns, in three groups.

**Measured** — read from the file, and verified against it by
`record/checks/manifest.py`:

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

**Chosen** — human judgement. Nothing in the files could confirm or deny these,
and they are the part of this dataset that could not be reconstructed:

| | |
|---|---|
| `exclude` | true = drop this frame everywhere. Set after inspecting frames at full resolution. Burst 1 is excluded for a reason visible in the frame: it still contains the diamond ring (F07) |
| `reference` | true = the frame the rung was aligned against. Exactly one per rung, chosen by eye as the sharpest. This matters: an arbitrary choice produced a visible ring artefact in the merged result on two rungs |
| `timestamp_true` `clock_offset_s` | corrected time, where the offset is known; blank where it is not. Belongs here rather than with the measured columns because the 135 s offset is a choice, not a reading — see Known issues |
| `exclude_reason` `notes` | free text |

`checks/manifest.py` validates the measured columns against EXIF, and checks the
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

- **Burst 1 still shows the diamond ring.** Totality had not fully begun when
  the run was triggered — the first burst caught a bead on the upper-left limb,
  and the second, ~6 s later, did not (F07). A bead is orders of magnitude
  brighter than the corona and floods the inner region with glare, so burst 1 is
  excluded from the corona stacks. It is the best frame in the set for the
  diamond ring itself.
- **`focal_mm` is not constant across the set**: 500 mm on lights and flats,
  150 mm on flat-darks, 467 mm on bias. Only the flats need to match the lights,
  and they do. The others are capped-lens frames where the zoom position has no
  effect on what the sensor records.
- **Flats are on the bright side** (~0.85 mean in the preview JPEGs, a few
  hundredths of a percent of pixels clipped). Usable, but not ideally exposed.
- **`flat-darks/` and the ISO 100 bias were shot on 15 August**, three days
  after the event. Fine for these frame types — bias and very short darks are
  temperature-insensitive — but note the date gap.
- **Camera clock.** It ran ~135 s behind real time on 12 August, and drifted
  further before the 15th. `timestamp_camera` is the untouched EXIF value;
  `timestamp_true` carries the correction where it is known and is **blank
  where it is not**. Nothing in the RAW files has been modified.

  The 135 s is *assumed, not measured*: no independent clock was recorded, so
  the offset was set by taking the first light frame as C2 (D04). Differences
  between timestamps are sound; absolute times inherit that assumption, and
  cannot be used to argue when the run started — that is what makes the run's
  timing circular from the timestamps alone, and why F07 settles it from the
  pixels instead.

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
python3 record/checks/manifest.py data/e07a-corona-hdr
```

Checks every listed file exists, sizes match, EXIF matches the manifest, and no
file on disk is missing from it. Needs nothing but Python.
