# e06-timelapse — analysis

54 frames, 19:13 to 21:16, from a Canon EOS 1200D at 18 mm on a fixed tripod
with a solar filter. Not a timelapse: the intervals are deliberate rather than
regular, and the filter comes off and goes back on.

```
01_suns.py       find the Sun, establish the arc    measurements/sun-track.json
02_composite.py  the whole eclipse on one frame     out/composite-*.jpg
03_brightness.py photometry                         measurements/sky-brightness.json
renders/brightness.py                               out/figures/brightness.png

common.py        paths, times, exposures, Siril decode
raws.py          CR2 -> displayable RGB at full resolution
```

## Previews are not data

`data/e06-timelapse/jpeg/` holds previews made by `method/lib/raw2preview.sh`:
ImageMagick over dcraw, downscaled to 3000 px, chroma subsampled, no EXIF. That
script states that nothing downstream should read them, and it is right.

They are still used in `01_suns.py`, to locate the Sun. That is legitimate:
finding where a bright object sits does not depend on what any pixel is worth,
and a 3 px residual in preview space is 5 px against a 43 px disc. Every pixel
that reaches a deliverable comes from the raws, through `raws.py`.

## The structure of the sequence

| | | |
|---|---|---|
| 19:34 - 20:27 | every ~305 s | filtered, constant EV 16 |
| 20:30 - 20:32 | every 4-25 s | filter off, EV 16 down to 6 |
| 20:37 - 20:57 | every ~305 s | filtered, EV 16 |
| 21:02 - 21:16 | irregular | camera repointed, filter off, sunset |

## The fact the composite rests on

The camera did not move between 19:34 and 20:57. This is measured, not
assumed: the Sun's position across those 27 frames follows one smooth path,
x 172 to 772 and y 726 to 1471, with a residual of 3.05 px about a quadratic
fit. The five frames after 21:02 miss that path by hundreds of pixels and are
rejected, which is the camera being repointed for the sunset.

Because the pointing is common, no registration and no projection is needed.
A Sun measured in one frame can be drawn onto another at the same coordinates.

Discs are placed at the fitted path position rather than at each frame's own
centroid. The centroid of a crescent is not the centre of the Sun and moves by
up to a disc radius as the crescent thins; using it would scatter the discs
along the arc by that much.

## The base plate

`IMG_0611`, 20:31:42, one second at ISO 100 with the filter off, taken at the
same pointing. It carries the corona, the landscape and the twilight together,
so totality is already in place and nothing has to be assembled into it.

**A single frame, deliberately, not a merge of the ladder.** Nine further
frames bracket it, stepping the shutter from 1/1000 s to 1 s. Merging them was
built, measured against this frame, and found worse; the code has been removed.

The reason is not dynamic range. `IMG_0611` clips only within about 40 px of
centre -- 1169 pixels, which at 18 mm holds a couple of pixels of real
chromosphere, so there is very little to recover. Against that, a raw path
gives up the camera's lateral chromatic aberration correction and its noise
reduction, and debayering by binning halves the resolution of a ring already
only 25 px across. The merged core fringed red and cyan and speckled where the
camera's rendering is smooth. Taking luminance from the merge and colour from
the JPEG removed the fringing and still lost, the core desaturating to grey.

The conclusion is about the focal length, not the method: at e07's 500 mm the
same ladder is well worth merging, which is what `e07a` does.

A related trap, if this is ever revisited: the JPEGs cannot be merged even
approximately. Where the sensor recorded nothing -- sky in the 1/1000 s frames
reads -1 ADU above black -- the camera still writes [87 32 68]. That pedestal
is per channel, varies between frames, and is not invertible.

## Composites

Two files at full sensor resolution, 5202x3464, developed from the CR2 files.
16 phases each, discs at recorded size.

| | |
|---|---|
| `composite-coloured.*` | a chosen warm solar colour |
| `composite-plain.*` | neutral |

Each is written twice: an 8-bit JPEG to share, and a **16-bit PNG to edit**.
The canvas is float throughout, so scaling by 257 rather than 255 at the end
spreads it over the full 16-bit range and keeps the precision the float
carried. Curves and levels then have real headroom instead of 256 steps --
which matters most in the sky gradient, the part of this image least able to
survive being pushed. ImageMagick writes it; PIL does 16-bit PNG only in
greyscale.

Selection is by separation along the path rather than by frame number: at least
45 px in preview space, against the ~60 px the Sun moves between five-minute
frames.

Every selected frame is kept, including the faintest. At **20:52:30** the Sun
was low, extinction heavy, and it was still being exposed at EV 16: peak 44 ADU
against a border sigma of 5.8, where its neighbours are at 200 to 6000. Five
minutes later the photographer had moved to EV 12 and the frames recover.

Cutting that frame's background straight away leaves speckle rather than a
shape, which is why each cut is smoothed by 1.5 px first -- no shape worth
having, on a disc 43 px across, and about three times less noise for the cut to
clear. The crescent survives as a soft but real one. That is better than
dropping it, which would leave a ten-minute hole in the egress arc.

A magnified version was built and dropped. At 18 mm the disc is about 25 px
across and its edge is soft, so enlarging it resolves the sensor's noise and
the lens's limit rather than the Moon's limb.

Every disc is rendered from luminance and then tinted. Carrying the frame's own
RGB through instead keeps the solar filter's cast, which is green through this
filter and means nothing physically.

Each disc has its background removed using the border of its cut, taken three
standard deviations above the median rather than at it. The gamma encoding that
follows is very steep near zero -- a residual at one per cent of the peak
becomes twelve per cent of full scale -- so a cut at the median leaves a visible
grey square around every disc.

Each is then scaled so its peak reaches 248, and gamma encoded so its falloff
matches the base plate's. The cores are saturated in every frame, so the peak
carries nothing to preserve. Photometry is done in `03_brightness.py`, never
here.

Blending is a maximum, after each cut has its own background removed. The
removal is not optional -- the camera's JPEG rendering lifts even a filtered
frame's empty sky to a median near 55, and a maximum against darker twilight
pastes that as a grey rectangle around every disc.

## Photometry

Read from the CR2 files through Siril, because a JPEG has a gamma and a tone
curve and its values are not proportional to light. Measured on the green
pixels of the undebayered mosaic, with the black level removed and the result
scaled by 2^EV100 so that frames taken at ten different exposures sit on one
scale. The scale is arbitrary; it is consistent across frames.

The filter splits the sequence into two complementary measurements.

**Solar flux** needs the filter on and is continuous across both partial
phases. It falls by three decades from 19:34 to totality.

**Sky brightness** needs the filter off. Through the filter the sky reads zero
above the black level, so the sky curve exists only in the intervals where the
filter was off. Between the pre-filter frames and totality it drops by about a
factor of 6000, some 9.5 magnitudes.

Frames whose sky patch is below 20 ADU carry no sky measurement and are
dropped; so are three sunset frames whose patch is clipped at the sensor's
white level of 13585.

Solar flux after totality is **not** a measure of obscuration alone. The Sun is
approaching the horizon and atmospheric extinction is falling fast, which is
why the egress branch declines rather than recovering to its ingress values.

## Things worth knowing about the code

Siril writes FITS bottom-up, so a sensor row is not a JPEG row. Without the
flip, a patch chosen in the sky lands on the ground and the Sun is looked for
where it is not. `03_brightness.to_sensor` is the only place this is handled,
and everything else is stated in JPEG coordinates.

## Numbers chosen by eye

- the tint for the coloured composites
- the disc separation, 45 px in preview space
- the peak the discs are scaled to, 248
- the background cut at three sigma, and the 1.5 px smoothing before it
- the sky patch used to match each development to its preview
- the sky patch, upper right and clear of the arc
- the 20 ADU floor below which a sky reading is called absent

Measured: the arc and its residual, the disc positions, the flux, the white
level.
