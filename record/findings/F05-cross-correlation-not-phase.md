---
id: F05
date: 2026-08-18
phase: analysis
status: settled
---
# F05 — Use cross-correlation, not phase correlation, to register a corona

**Context.** Siril cannot register these frames from a script: star alignment
aborts on a starless field, and Image Pattern Alignment is GUI-only because it
needs a mouse selection. Automating the pipeline meant reproducing it.

**The trap.** Siril's documentation calls it "cross correlation in the spatial
domain". That is not a synonym for phase correlation, and the difference decides
the result. Phase correlation whitens the spectrum — divides by magnitude — so
every frequency counts equally, noise included.

**Measured**, fitted disc centres after alignment (lower is better):

| method | spread |
|---|---|
| phase correlation, full window | 17.4 px |
| phase correlation, corona annulus | 17.1 px |
| phase correlation, centred rectangle | 17.3 px |
| **cross-correlation, centred rectangle** | **1.1 px** |
| Siril pattern alignment (manual selection) | 3.0 px |

**Note.** Three attempts to fix phase correlation by changing the *region* all
failed identically, which was the signal that the region was never the variable.
Plain cross-correlation weights by signal power, so bright corona structure
dominates. The sign convention is opposite to the whitened version.

**Also.** A correlation method cannot grade itself — the residual test is
circular, since the shift was chosen to minimise it. An independent arbiter is
required; fitting disc centres served.

*verified_by:* `analysis/align.py`, `analysis/03_shifts.py --from-siril`
