# decisions

What was chosen and why, in rough chronological order. Schema in
`../SCHEMA.md`.

| | phase | |
|---|---|---|
| [D01](D01-capture-over-bluetooth.md) | preparation | capture over Bluetooth, not tethered USB |
| [D02](D02-bracket-3ev-5-frames.md) | preparation | Cont. Bracket 3.0 EV × 5, base 1/60 at f/8 ISO 400 |
| [D03](D03-sigma-rejection-3-3.md) | analysis | stack with sigma clipping at 3σ / 3σ — Siril's default, unexamined |
| [D04](D04-clock-anchored-to-c2.md) | analysis | anchor the camera clock by taking the first light frame as C2 |

A decision cites the finding that justifies it. Where the reasoning needs more
than a few lines, it lives in `method/` and the decision points at it — these
files stay short so the set can be read end to end.
