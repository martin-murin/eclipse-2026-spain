# eclipse-2026-spain

Total solar eclipse, 12 August 2026. Observed from the Ebro valley, Teruel
province, Spain (40.95017 N, 1.42519 W, about 1000 m), on an expedition of
Astronomický Klub Bratislava. Totality lasted 102 s, beginning 20:30:09 local
time with the Sun a few degrees above the horizon and setting 37 minutes later.

Ten experiments were run across eight cameras. This repository holds the capture
scripts, frame manifests, analysis pipelines and the reasoning behind them.
It does not hold the image data -- see [Data](#data).

## Layout

| | |
|---|---|
| `experiments/` | one directory per experiment: `capture/` what the camera was told to do, `analysis/` the pipeline that processed it, `out/` its products |
| `data/` | frames, one directory per camera. `MANIFEST.csv` and `README.md` are tracked; the pixels are not |
| `record/` | claims, findings and decisions, with the code that re-derives them |
| `method/` | tools and documentation not specific to one experiment |
| `export/` | finished images, watermarked. Tracked as a README only |

## Experiments

| | instrument | subject | state |
|---|---|---|---|
| `e01-polarimetry` | Nikon D3200, 600 mm, linear polariser | coronal polarisation, four polariser angles | complete |
| `e02-thermography` | Canon EOS 550D + 600D | exposure ladders, two focal lengths | data, not pursued |
| `e03-wide-hdr` | Nikon Z 50, 16 mm | wide-field HDR, corona in landscape | not pursued |
| `e04-beads-fx7` | Sony FX7 | Baily's beads, video | data not yet held |
| `e05-flash-spectrum` | Panasonic, diffraction grating | flash spectrum at C2 and C3 | complete |
| `e06-timelapse` | Canon EOS 1200D, 18 mm | partial phases through sunset | complete |
| `e07a-corona-hdr` | Sony A7R III, 500 mm | corona, 5-rung HDR bracket | complete |
| `e07b-beads-a7r3` | Sony A7R III, 500 mm | Baily's beads at C3, 37 frames | complete |
| `e07c-beads-on-corona` | derived from e07a + e07b | beads composited on the corona | complete |
| `e07d-landscape-corona` | derived from e07a | corona at true scale over the landscape | complete |
| `e07e-partial-phase` | Sony A7R III, 500 mm | the last crescent, 26 s before C2 | complete |

`e02` and `e03` are marked *not pursued*. Both recorded data and neither will be
analysed; the reason differs and is recorded in each experiment's own README.

Every experiment recorded data. Not all of it is here: several cards remain with
the members who shot them and will be added as they arrive. An experiment with no
data directory is therefore awaiting frames, not missing them.

Depth is uneven by origin, not by intent: the experiments were run by different
people to different standards, and several produced data without an analysis
plan. Each directory records what it is rather than being forced into a common
shape.

## Data

30 GB of raw frames so far, held outside git and archived separately. Every frame is
mode 444. What travels with the repository is `MANIFEST.csv` -- one row per
frame, verified against the files' own EXIF by `record/checks/manifest.py` -- and
a README describing the set, its calibration and its camera clock offset.

Camera clocks were not synchronised on the day. Each camera's offset from real
time was measured afterwards, from frames whose true time is known independently,
and is recorded in its manifest as `timestamp_true`. The offsets range from 2 s
to 51 minutes.

## record/

The analysis is stated as 156 claims, 28 findings and 11 decisions.

A claim is a number with a derivation. `record/extract/` re-computes every one
from the data, `verify.py` compares the result against `claims.json`, and
`constants.py` is generated from it so the pipelines cannot drift from what was
measured. The registry is a projection and is never edited by hand: a measured
claim is changed by changing the data, a defined one by changing the decision
that sets it.

`SCHEMA.md` specifies the formats. `verify.py` is the entry point.

## method/

`processing/corona-hdr.md` and `processing/beads.md` describe how the two
finished image sets were produced, in enough detail to obtain a similar result
rather than a byte-identical one. `exposure/` computes bracket ladders for a
given corona brightness. `lib/` holds the watermarking, preview and EXIF tools.

## Credit

The expedition was organised and co-funded by Astronomický Klub Bratislava, which
receives the finished images.

Analysis, processing and everything in `record/` and `method/` is the work of
Martin Murin, as is the e07 series -- capture and all.

The other experiments were run on separate equipment by expedition members.
Authorship of the remaining data sets is not yet recorded.

## Licence

| | |
|---|---|
| software | MIT |
| documentation | CC BY 4.0 |
| photographs | all rights reserved, and not distributed here |

Everything executable is MIT: the analysis pipelines, the capture scripts, the
code in `record/` and the tools in `method/`. Everything written is CC BY 4.0:
the findings, decisions, processing manuals, manifests and READMEs. Both are
usable commercially, with attribution.

See `LICENSE` for the terms and the copyright holders.
