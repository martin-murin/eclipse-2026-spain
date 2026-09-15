---
id: F15
date: 2026-08-23
phase: preparation
status: settled
---
# F15 — Only the AF/MF switch is visible over USB, and it has no name

**Measured.** `probes/usb-lens-visibility.sh`, 2026-08-23. The probe changes
nothing itself: it snapshots all 103 config properties, has the operator move
one physical control, and snapshots again. Whatever value moves can see that
control. Two baselines were taken first with nothing touched, and **zero
properties drifted on their own**, so every difference below is the switch.

| control | visible | where |
|---|---|---|
| AF / MF switch | **yes** | `/main/other/d235`, `/main/other/d236` |
| VC (stabilisation) | no | nothing moved |
| zoom position | no | nothing moved |
| focus limiter | no | nothing moved |

The lens runbook asserted none of them are visible, citing zero matches in
the config tree. Three quarters right, and wrong about the fourth for an
instructive reason: `d235` and `d236` are unlabelled vendor properties. A search
by name cannot find them, because they do not have one. The first version of
this probe made the same mistake in the other direction — it grepped for likely
names, matched `/main/actions/manualfocus` and a property called `Zoom`, and
reported both switches visible. An action that drives the focus motor is not
the AF/MF switch, and a property named Zoom is not the zoom ring's position.

**Consequence.** A preflight check can verify the lens is in MF, which is the
one lens setting whose being wrong would ruin every frame. It cannot verify VC
is off, the zoom is at 500 mm, or the limiter is where it should be — those
need eyes on the body, and the runbook has to keep saying so.

Reading `d235`/`d236` usefully needs one more step: knowing which value means
MF. The probe shows they move, not what they mean.

**Rules out.** A fully automated lens preflight. Also the reverse claim, that
the lens is entirely opaque to the host — it is not, and assuming so leaves the
one checkable setting unchecked.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/usb-lens-visibility-20260823-174827.log`
