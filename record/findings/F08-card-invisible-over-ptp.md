---
id: F08
date: 2026-08-22
phase: preparation
status: settled
---
# F08 — In PC Remote mode the SD card is not reachable over PTP

**Measured.** `probes/ptp-storage.sh`, 2026-08-22, Sony Alpha-A7R III on
gphoto2 2.5.28. `--storage-info` returns nothing at all — not an empty volume,
no volume. `--list-files` answers *"There is no file in folder '/'"* with a card
in the camera holding thousands of frames. `camera.ptp.storage_entries` = 0,
`camera.ptp.files_listed` = 0, `camera.ptp.card_visible` = false. Two runs
eleven minutes apart agree.

`--summary` is not empty, so this is not a dead link: the camera answers with
its full property table. It exposes settings and refuses to expose storage.

**Consequence.** A tethered host can neither make the camera write to its card
nor read what is on it. That is the mechanism behind F01 — frames triggered over
USB have nowhere to land except SDRAM, from which they must be retrieved or
lost. And bulk offload over USB is impossible, so the card comes out and goes
into a reader, which is what was done.

**Rules out.** `capturetarget=card` as a fix for F01: there is no card visible
to target. Any workflow that offloads over the cable between runs. Any
verification step that lists files on the camera to confirm a capture worked —
it will report zero whether the capture succeeded or not.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/ptp-storage-20260822-180100.log`
