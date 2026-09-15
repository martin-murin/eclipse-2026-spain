---
id: D01
date: 2026-08-10
phase: preparation
status: adopted
basis: attested
attested_by: Martin
depends_on: [F01, F02]
experiment: all
---
# D01 — Capture over Bluetooth, not tethered USB

**Context.** Totality is 102 s at the observing site, and the capture method
sets how many bracket ladders fit inside it. There is no second attempt.

Planning used a preliminary 85 s, taken before the site was fixed; the real
figure came from the site's own coordinates. Nothing below turns on it — the
comparison between methods is a ratio, and the ratio does not move.

**Decision.** Drive the camera over BLE with held-shutter bursts, from a laptop,
started once at C2. No cable at any point.

**Because.** One held press fires the whole 5-frame bracket in ~1.7 s (F02),
giving 16 ladders in 95 s. Tethered capture manages ~5, because every frame pays
a USB transfer that is then discarded (F01).

**Rejected.**
- `--trigger-capture` — loses every frame (F01)
- `--capture-image` tethered — works, but 3.05 s/frame; kept as the fallback
- Sony's phone app — one tap is one frame, no intervalometer, occupies the phone
- Wired timer remote — no time to obtain

**Consequences.** No frames land on the laptop; the card is the only copy until
offload. The camera must be in shooting mode or BLE commands are silently
ignored. Bluetooth Rmt Ctrl must be ON *before* pairing, and a network reset
turns it back off.

*supersedes:* —
