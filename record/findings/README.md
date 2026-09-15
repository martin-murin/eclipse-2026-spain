# findings

What turned out to be true, in rough chronological order. Schema in
`../SCHEMA.md`.

| | phase | |
|---|---|---|
| [F01](F01-usb-capture-loses-frames.md) | preparation | gphoto2 `--trigger-capture` never writes the frame to the card |
| [F02](F02-ble-fires-full-bracket.md) | preparation | one held BLE press fires the entire 5-frame bracket |
| [F03](F03-moon-moves-against-corona.md) | analysis | the Moon moves against the corona; no single shift aligns both |
| [F04](F04-glare-shrinks-the-disc.md) | analysis | apparent disc size depends on exposure; the disc is ~1% elliptical |
| [F05](F05-cross-correlation-not-phase.md) | analysis | use cross-correlation, not phase correlation, to register a corona |
| [F06](F06-reference-frame-matters.md) | analysis | the reference frame choice is real, and it is a judgement |
| [F07](F07-first-burst-caught-the-diamond-ring.md) | analysis | the first burst caught the diamond ring; the second did not |
| [F08](F08-card-invisible-over-ptp.md) | preparation | in PC Remote mode the SD card is not reachable over PTP |
| [F09](F09-setconfig-costs-seconds.md) | preparation | a setting change costs ~2.4 s — almost all of it a 200 ms poll loop in the driver |
| [F11](F11-settings-apply-to-the-next-frame.md) | preparation | a setting change applies to the very next frame, and costs less attached to one |
| [F15](F15-lens-switches-mostly-invisible.md) | preparation | only the AF/MF switch is visible over USB, and it has no name |
| [F14](F14-layer4-costs-a-frame.md) | preparation | the BLE link can only be proved by firing; a half-press is silent |
| [F12](F12-choice-lists-are-not-capabilities.md) | preparation | the camera offers settings the rig cannot reach, and reaching for them is slow |
| [F13](F13-gphoto2-loses-frames-to-filename-collision.md) | preparation | repeated tethered captures collide on one filename and are silently lost |
| [F10](F10-menu-locks-out-capture.md) | preparation | the menu blocks the shutter; the BLE link does **not** block the menu |

An entry marked *open* has no receipt yet: the probe that would settle it is
written and committed but has not been run against the camera. The claim it
would produce is named in the entry. That is deliberate — a finding with a
stated gap is honest, where the same sentence asserted without evidence is not.
Once the probe runs, `verify.py` fails until the entry is either settled or
carries an `awaiting:` line saying what is still missing.

Several record what looked like the cause and was not. That is deliberate: on
this project a plausible wrong explanation repeatedly cost more time than an
unknown one.
