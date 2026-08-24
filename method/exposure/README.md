# exposure

What shutter speed the solar corona needs, for any rig.

```
python3 method/exposure/corona_exposure.py
python3 method/exposure/corona_exposure.py --iso 800 --fnum 6.7 --extinction 4
python3 method/exposure/corona_exposure.py --base 1/30 --steps 2.0 --frames 5
```

Prints what each coronal feature needs on the given rig, which rung of the
given bracket comes closest, and by how many stops it misses.

## The table

Espenak's standard corona exposure guide, at its published reference of f/8,
ISO 100, Sun high in the sky:

| feature | shutter |
|---|---:|
| prominences | 1/2000 |
| Baily's beads | 1/1000 |
| corona 0.1 R☉ | 1/500 |
| corona 0.5 R☉ | 1/60 |
| corona 1 R☉ | 1/15 |
| corona 2 R☉ | 1/4 |
| corona 4 R☉ | 1s |
| corona 6–8 R☉ | 3s |

The corona's brightness is measured, not derived — the table is quoted, and
nothing here recomputes it. Espenak also states it as `t = f²/(ISO·Q)` with a
brightness factor Q per feature; the times are quoted rather than the Q values
because a mistranscribed Q fails silently. An earlier version of this project
carried Q values two orders of magnitude out and computed a base exposure four
stops from what was actually shot.

## Rescaling to a rig

```
t = t_table × (f/8)² × (100/ISO) × 2^extinction_stops × 2^filter_stops
```

Aperture, because light per unit area goes as 1/f². ISO, because the exposure
needed goes as 1/ISO. Extinction and filtration, because each stop doubles the
time.

## What is not in that formula

**Sensor format.** A full-frame and an APS-C body at the same f-number and ISO
need the same exposure for the same subject — f-number already expresses light
per unit area. Format changes framing and noise, not shutter speed. There is no
crop factor here, and adding one would be wrong.

**Focal length**, for the same reason: it is already inside the f-number.

What format and focal length do change is how many pixels the corona lands on,
which sets resolution and how far a stack averages the noise down. A different
question from the one this answers.

**Filters** are a parameter rather than an omission: `--filters` takes stops of
filtration, 0 for unfiltered totality. A solar filter for the partial phases is
5 orders of magnitude, far outside this table's range.

## The input that cannot be computed

Atmospheric extinction. At 6° altitude the light crosses roughly 9 airmasses
and the standard coefficient gives ~3 stops, but haze and humidity move it. No
arithmetic settles it — only pointing a camera at a low Sun does. It is a
parameter here because it is a guess in the field.

That uncertainty is the argument for a wide, coarse bracket over a narrow, fine
one: a 12 EV span absorbs a 2-stop error in the base, an 8 EV span does not.
See `record/decisions/D02`.

## Used by

`record/extract/exposure.py` imports `coverage()` to emit the `exposure.*`
claims, comparing the table against the ladder actually shot rather than an
assumed one. The numbers this prints and the numbers in the record are the
same numbers.
