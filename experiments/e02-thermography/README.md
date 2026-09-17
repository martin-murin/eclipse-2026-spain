# e02-thermography

Two Canon bodies on one mount lane through totality: a 550D at 400 mm and a
600D at 145 mm, each shooting three loops of a six-step exposure ladder. The
data is complete and calibrated. No analysis is planned.

## What it was for

A coronal temperature map, from the ratio of two iron emission lines —
**Fe XIV at 530.3 nm** against **Fe X at 637.4 nm**. Their ratio is
temperature-sensitive across the 1 to 3 million K the corona spans.

The method was to read those two lines off the camera's own Bayer mask, using
its red and green channels as narrowband filters and forming `(G x 1.3) / R`,
with 1.3 correcting atmospheric extinction. No filter wheel, no spectrograph,
two ordinary cameras.

## Why it cannot work

**A Bayer filter is not narrowband.** Green passes roughly 480 to 600 nm and
red roughly 570 to 670 nm, each about 100 nm wide. Both iron lines fall inside
those windows, but so does everything else in them.

**What fills them is the K-corona** — photospheric light Thomson-scattered off
free electrons. It is broadband, it is far brighter than the emission lines,
and it is present at every radius. A ratio of two 100 nm channels therefore
measures the colour of scattered sunlight, not the strength of two lines inside
it. The quantity the method needs is buried under one that is orders of
magnitude larger and occupies the same passband.

## The test

Rather than judge the method on this experiment's frames, it was run on the
best corona the expedition recorded: the calibrated HDR merge from
`e07a-corona-hdr`, 500 mm, forty frames across five exposure rungs.

`G/R` is **flat at 1.38 to 1.41 across the whole corona.**

Flat is the null result. A temperature structure would appear as a radial
trend; there is none. The value is the continuum's colour and the atmosphere's
extinction, and neither varies with height. The method fails on data far better
than this experiment's, so better frames here would not have rescued it.

## Not an operator error

The plan called for "no filters" during totality, and none were used. External
colour filters would have defeated the Bayer-as-narrowband idea, which is the
whole method. Nothing was done wrong on the day; the premise was unsound before
the camera was set up.

## What the data is

Both sets are fully calibrated — darks and flats for each body — and they are
the only frames in the expedition outside e07 that are. They hold an ordinary
HDR corona at two focal lengths, 400 mm and 145 mm.

**The Sun is off centre in both, and the corona is cut at the top edge.**
Measured from the frames rather than estimated, in solar radii from the centre
of the disc to each edge:

| | top | bottom | left | right |
|---|---|---|---|---|
| 550D, 400 mm | **1.60** | 6.42 | 3.74 | 8.31 |
| 600D, 145 mm | **3.48** | 18.62 | 16.13 | 17.06 |

The wider field of the 145 mm rig is therefore not the advantage it looks: the
corona runs off the top at 3.5 solar radii, and the 400 mm rig loses it at 1.6.
For comparison, e07a's radial profile reaches 2.67 solar radii on a disc that
is centred.

What can be made from this is a decision for the operator of these cameras, not
one taken here. See `capture/README.md` for what they were told to do and what
they actually delivered.
