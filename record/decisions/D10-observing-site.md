---
id: D10
date: 2026-08-12
phase: preparation
status: adopted
basis: attested
attested_by: Martin
depends_on: []
experiment: all
sets:
  site.lat_deg: 40.95017
  site.lon_deg: -1.42519
  site.elevation_m: 1000
  site.sexagesimal: "40 57 00.6 N, 1 25 30.7 W"
  site.place: "Ebro valley, Teruel province"
---
# D10 — Observe from 40°57'00.6"N 1°25'30.7"W, at about 1000 m

**Context.** The plan was the Ebro valley near Zaragoza, which gives **85 s** of
totality. Zaragoza is not on the centreline, and an open action to move toward it
estimated a gain of about 10 s.

This eclipse is also a low one. Totality ends **36 minutes before sunset**, so
the Sun sits a few degrees up throughout, and the site has to work for a low Sun
rather than an overhead one.

**Decision.** Observe from 40°57'00.6"N 1°25'30.7"W, roughly 1000 m above sea
level, in the Ebro valley in Teruel province.

**Because**, in the order the criteria bound:

- **Centreline proximity.** Totality is **102 s** here against 85 s at the
  planned site — 17 s more, better than the 10 s the move was predicted to buy,
  and 20% more totality. On a fixed frame rate that is 20% more data, and there
  is no second attempt.
- **A clear western horizon over flat ground.** With the Sun low, the horizon
  profile sets how late it stays up. Flat land as far west as possible keeps the
  Sun above the terrain rather than behind it.
- **Elevation, about 1000 m.** At a few degrees altitude the light crosses far
  more atmosphere than at the zenith, so extinction and seeing both matter more
  than they usually would. Height shortens that path.
- **Access by car**, on the highway. A site reached late or on foot is a site
  that can be missed.

**What did not bind.** Weather was checked and looked good across all of Aragón,
so it did not discriminate between candidates. Cooler air would have been
preferred for the seeing, and there was nowhere cooler — the day was hot
everywhere.

**Rejected.** The Ebro valley near Zaragoza: 85 s, off the centreline, and a
city rather than open ground to the west.

**Consequences.** Every contact time in `capture/settings.md` is computed for
these coordinates, and the 102 s follows from them. F16's clock offset compares a
measured C3 against a C3 predicted from this site, so the whole absolute-time
chain rests on this decision being what it says.

The elevation is approximate and was not surveyed. Nothing depends on it
numerically; it is recorded because it was a selection criterion.
