# e07e-partial-phase — data

Two moments of the partial phase, 12 August 2026. Sony A7R III, Tamron at
500 mm, f/8, behind the solar filter throughout.

**19:38:43** — under three minutes after first contact. The Moon has taken a
small bite from the limb and the rest of the disc is still there, carrying
about a dozen sunspot groups. One frame.

**20:29:43** — twenty-six seconds before second contact. A hairline arc, the
last sliver of photosphere before totality. A three-step bracket.

**21:04:10** — still partial, the Sun setting behind the ridge across the
valley. One frame, kept for the picture rather than for any measurement.

## Contents

```
raw/lights/   5   DSC07042, DSC07162 - DSC07164, DSC07362, ARW
jpeg/         5   previews — not data
MANIFEST.csv      one row per frame; `burst` separates the three moments
```

| burst | frame | shutter | ISO | ev_offset |
|---|---|---|---|---|
| 2 | DSC07042 | 1/1000 | 100 | — |
| 3 | DSC07362 | 1/800 | 1000 | — |
| 1 | DSC07162 | 1/4000 | 400 | −6 |
| 1 | DSC07163 | 1/500 | 400 | −3 |
| 1 | DSC07164 | 1/60 | 400 | 0 |

There is no `reference` column. Nothing here is stacked within a rung — the
bracket has one frame per rung and the other two frames are single images — so
no frame is a registration reference in the sense e07a uses the word. The
bracket's merge is aligned on ev−03, which is recorded in
`experiments/e07e-partial-phase/measurements/registration.json`.

## Times

The camera clock ran **135 s ahead** of real time, the same offset measured for
`e07a-corona-hdr` from the same body. EXIF records all three frames at the same
second; the Sun moves about 66 px between the first and last, which at this
plate scale is roughly ten seconds, so the bracket spans longer than the
timestamps resolve.

## Calibration

None of its own, and none needed — but the two bursts need different darks.

The 20:29 bracket is ISO 400 and its exposures are exactly `e07a`'s ev−06,
ev−03 and ev+00 rungs, so each takes the `e07a` dark built at its own shutter.

`DSC07042` is **ISO 100**, and no `e07a` master matches: those are all ISO 400,
and a dark carries the sensor's offset, which depends on ISO. `e07b`'s bias is
ISO 100, and at 1/1000 s dark current is negligible against the read pedestal,
so bias is the dark at that exposure.

`DSC07362` is **ISO 1000**, and nothing was shot at that ISO. It takes the flat
and no dark at all. Borrowing a master from another ISO would subtract the
wrong pedestal, and on a daylit scene sitting far above the noise floor the
pedestal is immaterial — so the honest choice is to skip it and say so rather
than borrow one and imply it fits.

```
e07a  master_dark_ev-06  master_dark_ev-03  master_dark_ev+00  master_flat
e07b  master_bias                                    (ISO 100)
none                                                 (ISO 1000)
```

The flat is shared by all four. A flat is normalised, so it carries no ISO
dependence; what it has to match is the optics, and it does.

Masters are CFA: calibrate first, debayer second.

## Known issues

- **The whole bracket is underexposed.** Even the longest frame reaches only
  about 5 per cent of full scale. The filter was still on and no rung used the
  sensor's range, so the merge buys signal-to-noise rather than dynamic range —
  nothing clips anywhere.

## Notes

- **The solar filter is still fitted**, so there is no corona in these frames
  and none can be recovered. What they hold is the photosphere and the lunar
  limb crossing it.
- **The fitted solar radius is 481.5 px** on `DSC07042` and 482 px on the
  crescent, an independent agreement to 0.1 per cent. The plate scale is
  1.98 arcsec/px, or 1446 km per pixel on the Sun.
- **`DSC07362` is not clipped anywhere** — it peaks at 0.27 of full scale in
  red. The camera's own JPEG preview clips about 0.3 per cent of its pixels,
  all of them in the Sun, so the disc arrives there as a flat magenta shape
  while the raw still holds the whole gradient across it.
- **Eleven sunspot groups** are measurable on `DSC07042`, the largest
  34 700 km across — 2.7 Earth diameters — with an umbra 68 per cent below the
  surrounding disc. Faculae are visible near the limb beside it.
- **These frames came from `eclipse-test/captures/`**, a directory of Sony
  frames outside the expedition's experiment structure. Only this bracket was
  brought across.
