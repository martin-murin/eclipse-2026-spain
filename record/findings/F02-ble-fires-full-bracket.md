---
id: F02
date: 2026-08-10
phase: preparation
status: settled
---
# F02 — one held BLE press fires the entire 5-frame bracket

**Measured.** Holding the shutter over Bluetooth for 2.5 s produces all five
rungs — verified on the card by EXIF, 16 bursts × 5 frames, 0 short bursts,
every burst carrying `1/4000 · 1/500 · 1/60 · 1/8 · 1s`.

**Consequence.** The capture needs no cable, no PC Remote mode and no
libgphoto2. A 95 s run yields 16 complete ladders against ~5 tethered.

**Rules out.** The conclusion, reached three times from the camera's status
notifications, that "BLE cannot burst". That counter undercounts during rapid
firing: it reported 1 frame while the camera fired 5. The card is the only
ground truth — the error was caught by *hearing* five shutter actuations.

*verified_by:* `experiments/e07a-corona-hdr/logs/run-20260810-145601.log`,
`method/lib/exif-summary.sh`
