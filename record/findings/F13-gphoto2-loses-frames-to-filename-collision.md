---
id: F13
date: 2026-08-22
phase: preparation
status: settled
---
# F13 — Repeated tethered captures collide on one filename and are silently lost

**Measured.** The camera names every captured file `capt0000.arw` — not
`capt0001`, `capt0002`: the same name each time, because the file exists only in
SDRAM and is deleted after collection. gphoto2's `%n` substitution does not
disambiguate them either, since it counts within one invocation and each capture
here is its own invocation.

The result, from a six-frame run: the first frame saved, and the next five hit

```
File .../capt0000-1.arw exists. Overwrite? [y|n] ERROR: Could not get image.
```

**One of six frames survived.** The exit status is not obviously fatal, the run
completes, and the frames that were lost were captured — the shutter fired, the
data crossed the cable, and it was discarded at the last step for want of a
name.

**Consequence.** Any tethered capture loop must construct its own unique
filename per frame from something it controls — a loop counter — rather than
from `%f` or `%n`. And it must count the files that landed, not the captures it
requested, because the two differ silently.

This is the second way this camera loses frames that were successfully taken.
F01 is the first: `--trigger-capture` fires and never writes. Neither reports a
failure at the point where the frame is lost.

**Rules out.** Trusting a capture count from the capturing program. The only
honest count is files on disk afterwards.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/capture-timing-20260822-190036.log`
