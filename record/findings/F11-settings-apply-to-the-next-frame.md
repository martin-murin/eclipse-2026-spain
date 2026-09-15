---
id: F11
date: 2026-08-22
phase: preparation
status: settled
---
# F11 — A setting change applies to the very next frame, and costs less when attached to one

**Measured.** `probes/set-then-capture.sh`, 2026-08-22, six frames per mode,
shutter alternating 1/60 and 1/500 so every frame of mode B is a real change:

| | median |
|---|---|
| `--capture-image-and-download` | 4.256 s |
| `--set-config shutterspeed=X --capture-image-and-download` | 5.771 s |
| difference | **1.515 s** |

**Every frame carried what was asked for — 6 of 6.** The EXIF was read back off
each downloaded raw and compared against the value requested immediately
before it, not inferred from the camera reporting its own state.

**Two things follow, and they pull in opposite directions.**

The change is real by the time the shutter opens. F09 left this open: the
driver spends ~2.2 s polling until the camera *reports* a new value, and it was
not known whether the camera *applies* it sooner. It does. There is no window in
which a frame comes out with the previous exposure.

But the wait is not free either. Attaching the change to a capture costs 1.52 s
against the 2.42 s a standalone `--set-config` costs (F09) — cheaper, since the
process start and some of the polling overlap with preparing the capture, but
nothing like the 0.15 s that a bare no-op set takes. Roughly a second of the
poll loop is still being paid.

**Consequence.** Host-driven exposure was never viable, and this closes the last
route to it. A five-rung ladder with the host setting each shutter is 5 × 5.77 =
**28.9 s**, or 3.5 ladders in the 102 s of totality, against 12 bursts actually
delivered over Bluetooth. Even granting that the setting takes effect
instantly — the one thing that could have rescued the approach — it is eight
times too slow.

**Rules out.** The remaining hope in F09's open question: that skipping the
confirmation wait would make tethered exposure control affordable. The wait is
already partly skipped when a capture follows, and it is still far too slow.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/set-then-capture-20260822-190330.log`
