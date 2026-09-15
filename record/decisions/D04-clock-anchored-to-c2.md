---
id: D04
date: 2026-08-21
phase: analysis
status: adopted
basis: attested
attested_by: Martin
depends_on: [F07]
experiment: e07a-corona-hdr
sets:
  clock.offset_s: 135
  clock.anchor: "first light frame taken as C2"
---
# D04 — Anchor the camera clock by taking the first light frame as C2

**Context.** The camera clock ran behind real time on 12 August and no
independent time reference was recorded during the run. The frames carry EXIF
timestamps on the camera's own clock; nothing in the data fixes them to real
time.

**Decision.** Set the offset so the first light frame falls on C2 (`20:30:09`
at the site), giving `clock.offset_s` = 135 s, and apply it to every frame
whose offset is known.

**Because.** Triggering was manual, started by eye on the diamond ring with
EclipseDroid counting down from GPS, so the first frame is within a few seconds
of C2. No better anchor survives.

**Rejected.**
- Leave `timestamp_true` blank — loses the ability to place frames in the
  eclipse at all, and the offset is right to within seconds
- Anchor on C3 and the last frame — the run stopped early by choice, so the
  last frame has no fixed relationship to any contact time

**Corroborated (F16).** e07b caught C3, which is predicted independently from
the site coordinates, and that route gives 135.8 +/- 0.5 s without touching this
decision's assumption. The anchor was right. It also means the run began about
0.8 s after C2 -- a statement this decision alone could never have supported.

**Consequences.** This is the load-bearing one: **`timing.capture.first_light`
equals C2 by construction and is not evidence that the run began at C2.** Any
argument that the capture opened exactly on C2 is circular *from these
timestamps alone* -- F16 settles it from other data, not from this.

What is *not* circular is the elapsed time between frames: the camera's clock
rate is sound, only its zero point was assumed. So `timing.capture.window_s`
(68 s) is a measurement, and the frame-to-frame burst intervals are too.

The bias has a known direction. A human pressing the trigger on sight of the
diamond ring starts at or *after* C2, never before, so the true window most
likely sits a few seconds later than recorded. Totality ends at `20:31:51`, and
the recorded last light is `20:31:17`, so a few seconds of slip does not
threaten the margin.

**Corroborated.** F07: burst 1 shows the diamond ring and burst 2, one cadence
later, does not. The bead owes nothing to any clock — it is a fact about what
the Moon was covering — so it dates the start independently and puts it within
a few seconds of C2. The anchor stands on evidence rather than on convenience.

The circularity above is unchanged and still matters: `first_light` remains
equal to C2 by construction, and F07 is what may be cited for when the run
began, not the timestamp.

*supersedes:* —
