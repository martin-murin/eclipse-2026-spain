#!/usr/bin/env python3
"""Corona exposure from Espenak's table, rescaled to a rig.

    python3 method/exposure/corona_exposure.py
    python3 method/exposure/corona_exposure.py --iso 800 --fnum 6.7
    python3 method/exposure/corona_exposure.py --extinction 4
    python3 method/exposure/corona_exposure.py --base 1/30 --steps 2.0

Importable as well as runnable: `record/extract/exposure.py` calls `coverage()`
to turn the table into claims, so the numbers in the record and the numbers this
prints are the same numbers.

THE TABLE

  Espenak's standard corona exposure guide, quoted at its published reference of
  f/8, ISO 100, Sun high in the sky. Every value below is that table; nothing
  here is derived from first principles, because the brightness of the corona is
  not something arithmetic hands you -- it is measured, and someone else measured
  it.

  Espenak states it as t = f^2 / (ISO * Q) with a brightness factor Q per
  feature. Quoting the times instead of the Q values is deliberate: a
  transcribed Q silently produces a wrong answer, and an earlier version of
  this project shipped Q values two orders of magnitude out, which put the
  computed base four stops from what was actually shot.

RESCALING -- this part is just physics

    t = t_table * (f/8)^2 * (100/ISO) * 2^extinction_stops * 2^filter_stops

  Aperture: light gathered per unit area goes as 1/f^2.
  ISO: exposure needed goes as 1/ISO.
  Extinction: each stop of atmospheric dimming doubles the time.
  Filters: each stop of filtration doubles it too.

WHAT DOES *NOT* BELONG IN THAT FORMULA

  Sensor format. A full-frame body and an APS-C body at the same f-number and
  ISO need the same exposure time for the same subject: f-number already
  expresses light per unit area. Format changes framing and noise, not shutter
  speed. There is no crop-factor term here and adding one would be an error.

  Focal length, for the same reason -- it is already inside the f-number.

  What format and focal length DO change is how many pixels the corona lands
  on, which sets resolution and how much a stack averages down. That is a
  different question from what this file answers.

THE ONE INPUT THAT CANNOT BE COMPUTED

  Atmospheric extinction. At 6 degrees altitude the light crosses ~9 airmasses
  and the standard coefficient gives ~3 stops, but haze and humidity on the day
  move it. No arithmetic settles it; only pointing a camera at a low Sun does.
  It is a parameter here because it is a guess there.
"""
import argparse
import math

# Espenak's corona table: feature -> shutter in seconds at f/8, ISO 100, high Sun.
TABLE = [
    ("prominences",      1 / 2000),
    ("baily_beads",      1 / 1000),
    ("corona_0.1_rsun",  1 / 500),
    ("corona_0.5_rsun",  1 / 60),
    ("corona_1_rsun",    1 / 15),
    ("corona_2_rsun",    1 / 4),
    ("corona_4_rsun",    1.0),
    ("corona_6_8_rsun",  3.0),
]

REF_FNUM, REF_ISO = 8.0, 100.0

# Full-stop and third-stop shutter speeds a typical body offers. Only used to
# answer "which rung is nearest"; pass your own if the body differs.
SHUTTERS = [30, 25, 20, 15, 13, 10, 8, 6, 5, 4, 3.2, 2.5, 2, 1.6, 1.3, 1,
            0.8, 0.6, 0.5, 0.4, 1/3, 1/4, 1/5, 1/6, 1/8, 1/10, 1/13, 1/15,
            1/20, 1/25, 1/30, 1/40, 1/50, 1/60, 1/80, 1/100, 1/125, 1/160,
            1/200, 1/250, 1/320, 1/400, 1/500, 1/640, 1/800, 1/1000, 1/1250,
            1/1600, 1/2000, 1/2500, 1/3200, 1/4000, 1/5000, 1/6400, 1/8000]


def scale(fnum=8.0, iso=400, extinction=0.0, filters=0.0):
    """Multiplier taking a table value to this rig."""
    return ((fnum / REF_FNUM) ** 2 * (REF_ISO / iso)
            * 2 ** extinction * 2 ** filters)


def needed(fnum=8.0, iso=400, extinction=0.0, filters=0.0):
    """{feature: shutter seconds} for this rig."""
    k = scale(fnum, iso, extinction, filters)
    return {name: t * k for name, t in TABLE}


def nearest(t, rungs):
    return min(rungs, key=lambda r: abs(math.log2(r / t)))


def ladder(base, steps=3.0, frames=5, rungs=None):
    """The shutter times an n-frame, m-EV bracket produces around `base`.

    Cameras centre a bracket on the base, so a 5-frame 3 EV ladder reaches
    +/-6 EV. Returned sorted fast to slow, which is the order they merge in,
    not the order they fire in.

    Snapped to shutter speeds the body actually offers: 1/60 x 64 is 1.067 s,
    and no camera has that. It fires 1 s. Skipping the snap makes every
    comparison below wrong by the rounding.
    """
    rungs = rungs if rungs is not None else SHUTTERS
    half = (frames - 1) / 2
    return sorted(nearest(base * 2 ** (steps * (i - half)), rungs)
                  for i in range(frames))


def coverage(base, steps=3.0, frames=5, fnum=8.0, iso=400,
             extinction=0.0, filters=0.0, rungs=None):
    """How well a ladder covers the table. The question worth asking.

    For each feature: what it needs on this rig, which rung comes closest, and
    by how many stops that rung misses. A feature is `covered` when some rung
    is within one stop -- one stop is the tolerance a smooth radial gradient
    with no hard edges will forgive.
    """
    rungs = rungs if rungs is not None else ladder(base, steps, frames)
    want = needed(fnum, iso, extinction, filters)
    out = {}
    for name, t in want.items():
        r = nearest(t, rungs)
        off = math.log2(r / t)
        out[name] = {"needs_s": t, "nearest_rung_s": r,
                     "stops_off": off, "covered": abs(off) <= 1.0}
    return out


def fmt(t):
    return f"{t:g}s" if t >= 1 else f"1/{round(1 / t)}"


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--iso", type=float, default=400)
    p.add_argument("--fnum", type=float, default=8.0)
    p.add_argument("--extinction", type=float, default=3.0,
                   help="stops lost to atmosphere (a guess; see the docstring)")
    p.add_argument("--filters", type=float, default=0.0,
                   help="stops of filtration; 0 for unfiltered totality")
    p.add_argument("--base", default="1/60", help="the bracket's centre rung")
    p.add_argument("--steps", type=float, default=3.0, help="EV between frames")
    p.add_argument("--frames", type=int, default=5)
    a = p.parse_args()

    num, _, den = a.base.partition("/")
    base = float(num) / float(den) if den else float(num)
    rungs = ladder(base, a.steps, a.frames)
    cov = coverage(base, a.steps, a.frames, a.fnum, a.iso, a.extinction,
                   a.filters, rungs)

    k = scale(a.fnum, a.iso, a.extinction, a.filters)
    print(f"\n  rig        ISO {a.iso:g}   f/{a.fnum:g}   "
          f"extinction +{a.extinction:g}   filters +{a.filters:g}")
    print(f"             vs the f/8 ISO100 table: x{k:g} "
          f"({math.log2(k):+.2f} stops)\n")
    print(f"  ladder     {'  '.join(fmt(r) for r in rungs)}")
    print(f"             {a.frames} frames, {a.steps:g} EV apart, "
          f"span {a.steps * (a.frames - 1):g} EV\n")
    print(f"  {'feature':<20} {'needs':>9} {'nearest':>9} {'off by':>8}")
    print("  " + "-" * 50)
    for name, c in cov.items():
        flag = "" if c["covered"] else "   <-- not covered"
        print(f"  {name:<20} {fmt(c['needs_s']):>9} "
              f"{fmt(c['nearest_rung_s']):>9} {c['stops_off']:>+8.1f}{flag}")
    print("  " + "-" * 50)
    missed = [n for n, c in cov.items() if not c["covered"]]
    print(f"  {len(cov) - len(missed)}/{len(cov)} features within one stop"
          + (f"; missing: {', '.join(missed)}" if missed else "") + "\n")


if __name__ == "__main__":
    main()
