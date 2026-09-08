# Baily's beads — processing method

Turning a continuous single-exposure burst across second or third contact into a
sequence: an animation, a contact sheet, and a timing measurement. This is the
method used for the bead images in this repository.

Applies to a fixed-exposure burst of a rapidly changing subject. A bracketed
corona sequence needs a merge and a structure filter and is covered separately in
`corona-hdr.md`. Almost nothing transfers between the two beyond calibration.

**Reproducibility.** Stages 1–3 are scripted and deterministic. The stretch is a
single parameter and is stated. Layout choices in the presentation stages are by
eye.

---

## 1 · What determines the result

The subject changes over seconds and is never repeated. Almost everything that
decides whether the data is usable is fixed at capture, not in processing.

| | |
|---|---|
| exposure | Fixed for the whole burst. The beads brighten by orders of magnitude as the photosphere emerges; a varying exposure makes frames incomparable |
| frame interval | Must be constant. This is a drive-mode choice, below |
| duration | Long enough to bracket the contact with margin. 8 s was used, spanning C3 |
| shutter | Short enough that the emerging photosphere is not clipped. 1/4000 s at f/8, ISO 100 — approximately 2 stops under a photosphere estimate, deliberately |

**Drive rate.** Camera burst modes fill an internal buffer and then throttle to
card-write speed. A rate the buffer cannot sustain therefore changes the frame
interval partway through the burst, which destroys both the animation and any
timing derived from it. The slowest sustained rate that clears the required
frame count is the correct choice: here the slowest of four settings, giving
37 frames at a constant 222 ms over ~8 s.

Compute frames-needed ÷ seconds-available and select the slowest rate that
clears it. Peak frame rate is not the relevant figure.

---

## 2 · Pipeline

```
raw frames
   │  01_calibrate    master bias; calibrate, debayer. No stacking, no alignment
   │  02_align        fit the lunar disc per frame → shifts.json
   │  03_process      shift, crop, stretch, remove green → the deliverable
   ├───────────────────────────────────────────────── scripted
   │  renders/        video, contact sheets, radial composite, timing figure
   └───────────────────────────────────────────────── layout by eye
```

Full-resolution intermediates are not retained. At 18 GB per stage and a few
minutes to rebuild, only the cropped output is worth storing.

---

## 3 · Calibration

**No dark frame is required.** At 1/4000 s the dark current contributes far less
than the read noise already carried by the bias, so bias subtraction is the
correct calibration rather than a compromise. A bracketed sequence reaching 1 s
does need darks.

One consequence: cosmetic correction that keys off a dark is unavailable, so hot
pixels are not repaired. Across a burst of one scene they are identifiable by
inspection — they do not move while everything else does.

**The flat may be borrowed** from another sequence provided the optical
configuration is identical — same body, same lens, same aperture, same focal
length. A flat measures the optics and is normalised during calibration, so a
difference in ISO between the flat and the lights is immaterial as long as the
flat is paired with its own flat-darks.

---

## 4 · Registration

Frames are registered on the **lunar disc**, not on the beads.

The beads are the subject and must be free to move; the Moon is the thing that
should hold still. Registering on the beads would remove the motion being
photographed. On a long lens the camera also wanders under wind — here 144 px
horizontally and 129 px vertically over 8 seconds — and none of that motion is
real.

The disc is fitted from radial rays cast from an approximate centre, ~720 of
them, giving an absolute position per frame. Two properties follow: errors do not
accumulate along the sequence, and the fit carries its own check, since the
fitted radius must remain constant. Across this sequence it holds to 0.3 px.

**The frame must be blurred before fitting.** Per pixel the corona at this
exposure is far below the noise, and a fit on the raw frame fails outright —
median deviation of ~256 px against a true radius of ~505. A Gaussian blur of
σ ≈ 8 px brings the limb out and the same fit converges to ~2.5 px.

The corona is not faint in aggregate; averaged over a radial bin it sits hundreds
of standard errors above sky. It is faint per pixel. The blur allows the fit to
integrate in the way an observer's eye does when the disc is plainly visible.

Shifts are measured once and applied on the fly. No aligned intermediate is
written.

---

## 5 · Shift, crop, stretch

Order is significant: **shift, then crop, then stretch.**

The shift is sub-pixel and therefore interpolates, and interpolation must be
performed in linear light. Stretching first would interpolate between values that
have passed through a non-linear curve, which biases bright edges — here, the
entire subject.

Use linear interpolation, not cubic. A cubic kernel overshoots at a bead's edge
and introduces a dark rim around the brightest feature in the frame.

**Crop** is centred on the mean disc centre across the sequence, offset toward
the limb where the beads appear so that they sit within the frame rather than at
its edge. Two windows were produced: 1200×900 for the animation and contact
sheets, and 1800×1800 for the radial composite, which requires the whole disc.

**Stretch** is a midtone transfer, `mid` ≈ 0.001, black and white points left at
0 and 1. A single parameter is sufficient: the subject is a bright feature on a
dark field with no faint extended structure to recover.

**Green removal** is applied after the stretch, as is normal for SCNR — the
operation compares channels against one another, and the comparison that matters
is the one in the displayed image rather than in linear light. Retaining the cast
is a legitimate choice where chromospheric colour is the subject, since the
correction reduces saturation in exactly the material that is reddest.

---

## 6 · Presentation

| product | notes |
|---|---|
| video | Set the encoder **input** rate to frames ÷ real duration — 37 over 8 s is 4.625 fps. The output rate is then free (25 fps here) and the playback duration is exact. Each source frame is held for 25/4.625 = 5.4 output frames, a non-integer the encoder distributes; this is correct and is not the quantity to make integral. Half and quarter speed follow by scaling the input rate |
| contact sheet | Timestamps to two decimal places. The interval is 222 ms, so one decimal collapses distinct frames |
| radial composite | Bead phases displaced outward along the direction they occupy on the limb, with a single disc at the centre. Only a patch around the arc is taken from each phase — offsetting whole frames marches multiple copies of the disc across the canvas. Patches are combined with a maximum, not a sum, so a later brighter arc is not diluted by an earlier faint one |

**A static corona composite was attempted and rejected.** Averaging the bead-free
frames to produce a low-noise corona, then compositing the beads onto it,
introduced a propagating brightness artefact across the sequence. The gain in
corona noise did not justify it.

---

## 7 · Timing measurement

The sequence supports a measurement the images do not show.

Each frame is resampled onto a polar grid about **its own fitted disc centre**,
and the brightest value in a thin annulus at the limb is taken per position-angle
bin. This gives brightness as a function of position angle and time, from which
the time of first light at each angle follows.

That curve has two components. A broad smooth trend is the Moon's motion: light
arrives first where the limbs part first and later to either side. The residual
after removing it is lunar limb topography — a valley reveals the photosphere
early, a peak holds it back.

Two cautions:

- **The first bead is not the contact.** Light through a deep valley arrives
  before geometric contact — 0.78 s before, here. A predicted contact time refers
  to a mean limb, so the comparable quantity is the smooth trend, not the
  earliest bead.
- **The result is relative.** Converting delay to depth requires the rate at
  which the Moon uncovers the Sun at each position angle, which requires the
  ephemeris and the observer's position relative to the shadow axis.

Given an independently predicted contact time, this measures the camera clock
offset without assuming anything about when the run began — useful because a
camera clock is typically wrong by minutes and stamps only whole seconds.

---

## 8 · Verification

| check | method |
|---|---|
| registration | fitted disc radius constant across the sequence |
| interpolation | no dark rim at bead edges |
| crop | beads inside the frame for every frame, including the last |
| animation | play at 1× and confirm the motion is monotonic; residual jitter indicates a registration failure |

---

## 9 · Instrument-specific values

Transferable: the drive-rate reasoning, disc registration with a pre-blur,
shift-crop-stretch ordering, linear interpolation, the timing method.

Dataset-specific: exposure, frame interval, crop windows, stretch midtone, all
disc geometry.
