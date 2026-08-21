# Capture settings — corona HDR

The configuration used for the totality run. Values marked * are also in the
EXIF of every frame and are verified by `record/checks/manifest.py`.

## Circumstances — 12 August 2026

Local circumstances for the observing site, not for the city. Totality length
varies by tens of seconds across a few km, so the site coordinates are part of
the record.

```
site        40 57 00.6 N,  1 25 30.7 W       (40.95017, -1.42519)
            Ebro valley, Teruel province

partial begins   19:35:54                    C1
TOTALITY begins  20:30:09                    C2
maximum          20:31:00
TOTALITY ends    20:31:51                    C3   -- 1m 42s = 102 s
sunset           21:08:19
partial ends     Sun below horizon           -- no C4; sunset comes first
```

All times CEST. Obscuration 100.00%, magnitude 1.0158, whole eclipse 1h 32m 25s.

**Triggering was manual.** No script held a clock: the run was started by eye,
with EclipseDroid counting down from GPS. That is why the capture window is
recorded here from the frames rather than assumed from the predictions.

**What the frames caught.** 12 bursts spanning `timing.capture.window_s`,
measured from the EXIF timestamps.

The absolute placement of that window is weaker than the span, and the
difference matters. No independent time reference was recorded, so the clock
offset was set by taking the first light frame as C2 (D04). That makes
`timing.capture.first_light` equal to C2 **by construction** — it is not
evidence that the run opened on C2. The span is unaffected: the camera's clock
rate is sound, and 68 s is 68 s wherever the zero point sits.

The anchor is nonetheless sound, on separate evidence: the first burst caught
the diamond ring and the second, one cadence later, did not (F07). A bead is
the last photosphere before second contact and owes nothing to any clock, so it
dates the start to within a few seconds of C2 on its own.

## Camera — Sony ILCE-7RM3 *

```
Mode dial ............. M
Base shutter .......... 1/60 *
Aperture .............. f/8 *
ISO ................... 400 *
Quality ............... RAW, uncompressed
Exposure comp ......... 0
White balance ......... Daylight
Long Exposure NR ...... OFF
High ISO NR ........... OFF
Auto power off ........ OFF
Bluetooth Rmt Ctrl .... ON
```

## Drive — Cont. Bracket, 3.0 EV, 5 Image

Bracket order `- > 0 > +`.

```
rung   ev_offset   shutter *
  1       -6        1/4000
  2       -3        1/500
  3        0        1/60
  4       +3        1/8
  5       +6        1s
```

## Lens — Tamron 150-500 mm

```
Zoom .................. 500 mm *
Focus ................. MF, taped
Focus limiter ......... inf - 15 m
VC .................... OFF
```

## Trigger — `./eclipse`, BLE held bursts

```
--duration 72.0    --hold 2.5    --cadence 6.0    --lead 5.0
```

## Calibration frames

| | shutter | aperture | ISO | focal |
|---|---|---|---|---|
| darks | 5-rung bracket, as above | f/8 | 400 | 500 mm |
| flats | 1/80 | f/8 | 400 | 500 mm |
| flat-darks | 1/80 | f/8 | 400 | 150 mm |
| bias | 1/8000 | f/8 | 400 | 467 mm |

All values EXIF-verified. Focal length differs on flat-darks and bias because
the zoom was moved after the session; both are cap-on frames.
