---
id: F17
date: 2026-09-06
phase: analysis
status: settled
---
# F17 — seeing varied 1.46× inside 72 s, and no amount of frame selection recovers it

**Measured.** Fitting an error function to the lunar limb of each ev-06 frame
gives its width directly. Across the eleven frames of that rung:

```
sharpest single   0.82 px      worst single   1.20 px      spread 1.46x
stack of all 11   1.14 px      -- close to the mean of its frames
best 4, stacked   1.11 px      integer alignment
best 4, stacked   1.10 px      sub-pixel alignment
```

A stack averages the point spread function along with the noise, so it cannot
be sharper than the frames going into it — 1.14 px against a best frame of
0.82 px. Selecting only the sharpest four does not fix this: 1.10 px, barely
better than all eleven and still far short of 0.82.

Sub-pixel registration was added on the theory that whole-pixel alignment was
throwing the gain away. It made no difference (1.11 → 1.10), which is the
result that matters: **the loss is not misalignment.** Seeing warps the image
non-uniformly across the frame, and no single shift — however precise — undoes
a warp.

**Consequence.** For a feature where sharpness matters more than noise, the
sharpest single frame beats any stack of this data. `ev-06_lucky.fit` was that
frame. For everything else the stack is right, because the corona needs the
signal-to-noise far more than it needs the last 30% of resolution.

**Rules out.** Lucky imaging on this dataset. It is the obvious thing to try —
select the good frames, stack those — and it does not work here, for a reason
that will not change with a better selection criterion. Anyone tempted to
sharpen these stacks by choosing frames should read the four numbers above
first. Also rules out sub-pixel registration as the fix; it was tried.

*verified_by:* the erf edge fit in the sharpness ranking; re-derivable from
`out/scratch/prominence/proc/` after `02_stack.py --keep`
