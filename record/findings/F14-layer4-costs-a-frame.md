---
id: F14
date: 2026-08-23
phase: preparation
status: settled
---
# F14 — The BLE link can only be proved by firing; a half-press is silent

**Measured.** `ble-doctor.py`, 2026-08-23, three runs against a healthy link:

| sent | camera replied |
|---|---|
| half-press down/up (`01 06`, `01 07`) | **nothing**, twice |
| full shutter (`01 06 · 01 09 · 01 08 · 01 07`) | `02 a0 20` then `02 a0 00` |

The camera notifies on the status characteristic when the shutter actuates and
not before. A half-press is accepted, acknowledged at the GATT layer, and
produces silence.

**Consequence.** There is no free health check. A successful write proves only
that the link is open, and that is exactly the state that fools people: layers
1–3 can be green — paired, bonded, trusted — while the camera discards every
command because it has not registered this laptop in its own list of remotes.
The write succeeds identically in both cases. So confirming the remote works
costs one frame, every time, and the pre-flight has to budget for it.

**Rules out.** A non-destructive layer-4 test. It also rules out treating
"commands accepted" as evidence of anything, which is the mistake the
`connect` script made — it wrote a half-press, saw no error, and reported the
link good.

The inverse error is worse and was briefly live in this repo: after `connect`
was folded into `ble-doctor.py`, the default mode sent a half-press and
demanded a notification, so it reported a **healthy** link as "the camera has
not registered us — re-pair". Re-pairing means a reset sequence through the
camera menus. Being sent to do that for no reason, before an eclipse, is worse
than being told nothing, and the default now says plainly that it has not
tested layer 4 rather than guessing.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/ble-link-20260823-144736.log` (half-press, silence),
`method/cameras/sony-a7r3/probes/logs/ble-link-20260823-144815.log` (shutter, 2 notifications)
