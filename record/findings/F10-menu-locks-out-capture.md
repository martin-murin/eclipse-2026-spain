---
id: F10
date: 2026-08-22
phase: preparation
status: settled
attested_by: Martin
---
# F10 — The camera does not fire while its menu is open; the BLE link does not block the menu

**Attested, not measured** — whether a menu opened is visible only on the
camera's own screen. `probes/menu-lock.py`, 2026-08-22, operator Martin.

| state | result |
|---|---|
| menu opened while BLE connected, idle | **yes** |
| fired with the menu open | **no** |
| fired with the menu closed (control) | yes |
| menu opened after disconnect | yes |

The control fired, so the failure in state B is the menu and not a dead link.

**This corrects what was believed.** Preparation carried two constraints: that
the camera will not fire while in its menu, and that the BLE link locks the
menu. The first is confirmed. **The second is false** — the menu opens normally
with the remote connected and idle. That belief had never been tested; it came
from a diagnostic script that was written to answer the question and whose
answer was never written down.

**Consequence.** A camera left sitting in its menu will silently ignore the
run. Nothing on the host reports it — the commands are accepted, the frames
simply never appear — so the only defence is the operator looking at the body
before the link goes up. That remains a real pre-flight item.

What does *not* follow, and was assumed to: that settings are unreachable once
connected. They are reachable. The discipline of setting everything by hand
before connecting is still right, because changing exposure mid-run is ruled
out by F09 and by having no reason to, but it is a choice rather than a
constraint the equipment imposes.

**Not tested.** Whether the body locks its UI while writing a burst to the
card. That was the original hypothesis behind the diagnostic and the current
probe now walks it (states C1 and C2), but the run that produced this finding
predates that addition.

*attested_by:* Martin. *verified_by:*
`method/cameras/sony-a7r3/probes/logs/menu-lock-20260822-180221.log`
