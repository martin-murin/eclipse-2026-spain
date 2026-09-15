---
id: F01
date: 2026-08-09
phase: preparation
status: settled
---
# F01 — gphoto2 `--trigger-capture` never writes the frame to the card

**Measured.** `probes/capture-timing.sh`, 2026-08-22, both modes against the
same camera in one session:

| | per frame | frames recovered |
|---|---|---|
| `--trigger-capture` | 0.154 s | **0 of 6** |
| `--capture-image-and-download` | 4.237 s | 6 of 6, 85.3 MB each |

The trigger returns almost instantly because it does nothing durable. The
camera fires, the shutter is audible, and afterwards `--get-all-files` recovers
nothing — checked explicitly rather than assumed. Root cause is libgphoto2
issue #966: `--trigger-capture` never calls `ptp_getobject`, and a Sony will not
finalise its card write until the host collects the image. Building libgphoto2
2.5.34 from source changed nothing.

This compounds with F08: there is no card to fall back on, because in PC Remote
mode the card is not reachable over PTP at all. A frame that is not collected is
not slow to arrive, it is gone.

The earlier figure for the working path was 3.05 s per frame; measured here it
is **4.24 s**, an 85.3 MB raw crossing the cable at roughly 20 MB/s.

**Consequence.** A tethered ladder is five frames at 4.24 s = 21.2 s, so about
**5 ladders** fit in the 102 s of totality — and that is with the camera driving
the bracket itself. Setting each exposure from the host instead costs 5.77 s a
frame (F11), which is 3.5 ladders. The Bluetooth run actually delivered 12
bursts inside the 68 s it was given.

**Rules out.** Every tethered path: `--frames` batching (reported success,
fired 1 of 10), `capturetarget=card` (no such option on this body), and the
PC Remote "Still Img. Save Dest." setting (`PC+Camera` is the only choice
offered — there is no camera-only mode).

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/capture-timing-20260822-190138.log`
