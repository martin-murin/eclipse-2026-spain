# Capture settings — wide-angle HDR

The configuration used for the totality run. Values marked * are also in the EXIF
of every frame.

## Circumstances — 12 August 2026

Site and contact times are those of `e07a-corona-hdr/capture/settings.md`; all
cameras stood at the same place. They are not repeated here, and `record/` parses
them from that file only.

## Camera

```
Body .................. Nikon Z 50, firmware V2.50
Lens .................. Nikkor DX 16-50 mm, set to 16 mm *
Mode dial ............. M *                 read-only over USB, set on the body
Aperture .............. f/5.6 *
ISO ................... 200 *
Quality ............... NEF (Raw)
Exposure comp ......... 0
Focus ................. manual, infinity    read-only over USB, set and taped
Capture target ........ Memory card         defaults to Internal RAM -- see below
```

No solar filter. At 16 mm the Sun occupies too few pixels to damage the sensor in
the exposures used, and nothing had to be removed at C2.

## The ladder

Seven steps, fastest first, as shot and confirmed in EXIF:

```
1/2000   1/500   1/125   1/30   1/8   1/2   2s
```

Measured cost per step on this body, from `method/cameras/nikon-z50/`:

```
670 ms   750    800     710    820   1280  2760      full round 7.79 s
                                                     fast round 2.93 s
```

Steps 1-4 expose the corona; steps 5-7 expose the landscape, which changes little
across totality. A flat loop of all seven would therefore spend most of the run
re-shooting the foreground.

## The sequence

21 rounds, fixed and pre-counted: a full 7-step round at the open, at mid-totality
and at the close, with fast 4-step rounds filling the gaps.

```
full  fast x9  full  fast x9  full        93 frames, 76.1 s estimated
```

The three full rounds are separately mergeable HDR sets, and the middle one falls
near maximum eclipse. Totality was 102 s, so the sequence was designed to finish
with margin rather than to fill the window.

Nothing in the loop reads the clock: the sequence is a fixed list, timed only for
reporting. Started by an operator pressing ENTER at C2.

## Notes on the body

Measured on the bench, 10 August 2026. Full detail in
`method/cameras/nikon-z50/README.md`.

- `capturetarget` defaults to **Internal RAM**, where captures never reach the
  card. The script sets it to `Memory card` on every run and prints it back.
- `expprogram` and `focusmode` are read-only over PTP. Both are set on the body,
  and the script stops and asks the operator to confirm them rather than
  proceeding.
- `gvfsd-gphoto2` claims the USB interface whenever the camera appears and
  respawns on demand. The script kills it at startup.
- `--set-config` costs essentially nothing on this body, so the shutter change is
  folded into the capture process. The Sony of e07 needed a different architecture
  for the same reason reversed.
