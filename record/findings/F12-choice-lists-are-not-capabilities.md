---
id: F12
date: 2026-08-22
phase: preparation
status: settled
---
# F12 — The camera offers settings the rig cannot reach, and reaching for them is slow

**Measured.** `f-number` advertises the full f/1–f/64 range whatever lens is
mounted; the Tamron 150-500 can do neither end. `iso` offers `Auto ISO` and
`50 Multi Frame Noise Reduction` in the same list as the plain ISO values.
Nothing in the enumeration marks any of it as unavailable.

Asking for what the rig cannot do is not refused, it is slow:

| set | median |
|---|---|
| `f-number` f/64 ↔ f/2 (neither reachable) | **14.03 s** |
| `f-number` f/8 ↔ f/11 (both reachable) | **2.41 s** |
| `iso` → `50 Multi Frame Noise Reduction` | **78 s** |

The aperture case is the lens motor driving to a stop it cannot reach and
timing out. The ISO case is not an ISO at all — it is a composite capture mode
the body enters, taking over a minute.

**Consequence.** A choice list is a menu of what the protocol can express, not
of what this camera with this lens can do. Any script that picks values by
inspecting the list will eventually pick one of these, and the failure is a
long stall rather than an error — which is the worst shape for something
running under time pressure.

So the values a probe or a capture script uses are hardcoded to what the rig
actually does. Two attempts to choose them programmatically both produced
absurd settings, and the second wasted a camera session before it was caught.

**Rules out.** Generalising these scripts across bodies and lenses by reading
the camera's own capability lists. There is no capability list — that is the
finding.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/setconfig-timing-20260822-182654.log`,
`method/cameras/sony-a7r3/probes/logs/setconfig-timing-20260822-183805.log`
