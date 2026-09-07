# Capture logs

Written by the BLE capture script. Times here are **laptop (real) time**; EXIF
times are **camera time**, which ran 135 s behind on 12 August. Every mapping
below was verified by adding that offset, not by filename.

| log | started | produced |
|---|---|---|
| `run-20260810-144659` | 10 Aug 14:46:59 | rehearsal, 2 bursts — smoke test |
| `run-20260810-145601` | 10 Aug 14:56:01 | rehearsal, **16 bursts / 80 frames**, full 95 s |
| `run-20260812-194511` | 12 Aug 19:45:14 | pre-flight check, 2 bursts, ~45 min before C2 |
| `run-20260812-202950` | 12 Aug 20:30:09 | **the eclipse — 60 lights**, 12 bursts |
| `run-20260812-205702` | 12 Aug 20:57:10 | **60 darks**, 12 bursts, 27 min after totality |
| `run-20260812-211007` | 12 Aug 21:14:12 | a flat attempt, not used |

## Two things these logs record that nothing else does

**Totality ran 12 bursts, not the 16 the rehearsal achieved.** The rehearsal used
`dur=95.0`; the eclipse run used `dur=72.0`. Fewer, but every one complete.

**Why the flats were shot by hand.** `run-20260812-211007` fired the usual 12x5
bracket at the twilight sky, which is the wrong shape for a flat — only the
correctly-exposed rung of a bracket is usable, so the run was abandoned. The
flats in `data/` (DSC07534-07566) were taken by hand at a single exposure
instead, which is why they are 33 frames in 4 seconds rather than 60 across 72.

## Not here

Flats and bias were shot by hand, so no script log exists for them. Roughly 30
further logs from 8-9 August are gphoto2 debugging that produced no surviving
frames; that story is in `record/findings/`, not here.

These logs cover this experiment's capture only, including its rehearsals and
the runs that produced its darks and its rejected flats. e07b was a separate,
hand-driven capture and accounts for itself in `experiments/e07b-beads-a7r3/`.
