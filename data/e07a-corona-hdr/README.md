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

One row per frame, 22 columns. Most are EXIF — `file`, `frame_type`, `shutter`,
`shutter_s`, `aperture`, `iso`, `focal_mm`, `camera`, `timestamp_camera`,
`bytes` — read from the files and verified against them by
`record/checks/manifest.py`. `experiment`, `session`, `source` are provenance.

The rest carry what the files cannot:

| | |
|---|---|
| `burst` | which of the 12 bracket firings. Burst N is the same moment in every rung — this is how frames are matched between rungs |
| `rung` `ev_offset` | position in the 5-frame bracket |
| `exclude` | true = drop this frame everywhere, with the reason in `exclude_reason`. Judged by eye at full resolution — 4 frames from burst 1 still show the diamond ring (F07), the other 16 are blurred by wind on a long lens |
| `reference` | true = the frame its rung was aligned against, one per rung, chosen by eye as the sharpest. An arbitrary choice produced a visible ring artefact on two rungs |
| `timestamp_true` `clock_offset_s` | corrected time; blank where the offset is unknown |
| `exclude_reason` `notes` | free text |

`checks/manifest.py` also checks these for self-consistency — one reference per
rung, on lights only, never both reference and excluded.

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
- **Camera clock ran 135.8 ± 0.5 s behind real time**, measured by comparing
  third contact in the e07b bead sequence against the C3 predicted for the site
  coordinates (F16). `timestamp_camera` is the untouched EXIF value;
  `timestamp_true` adds the correction, and is blank where the offset is not
  known. Nothing in the RAW files has been modified.

## Notes on the calibration set

None of this affects using the data. It is written down so that the numbers in
the manifest are not a surprise, not because anything needs fixing.

- **Everything in this set is ISO 400** — lights, darks, flats, flat-darks and
  bias alike. (e07b is the ISO 100 run; the two are easy to mix up.)
- **`focal_mm` varies**: 500 mm on lights and flats, 150 mm on flat-darks,
  467 mm on bias. Only the flats have to match the lights, and they do. The rest
  are capped-lens frames, where zoom position changes nothing the sensor records.
- **`flat-darks/` were shot on 15 August**, three days after the event. Bias and
  very short darks are temperature-insensitive, so the gap does not matter.
- **The flats are on the bright side** — 0.86 mean in the previews, with no
  meaningful clipping. Usable; not ideally exposed.

## About `jpeg/`

Previews, not data — downscaled and recompressed so the set stays browsable
(137 MB against 16 GB of RAW). Nothing downstream reads them. Delete freely;
regenerate with `method/lib/raw2preview.sh data/<experiment>`.

## Verifying

`python3 record/checks/manifest.py data/e07a-corona-hdr` — checks every listed
file exists, sizes and EXIF match, and nothing on disk is missing from it.
