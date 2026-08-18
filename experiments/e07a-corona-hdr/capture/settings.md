# Capture settings — corona HDR

The configuration used for the totality run. Values marked * are also in the
EXIF of every frame and are verified by `record/verify/check_manifest.py`.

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
