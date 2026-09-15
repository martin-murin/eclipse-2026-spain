# nikon-z50

Everything specific to the Nikon Z 50 as it was used on this expedition: one
body, one lens, driven over USB by gphoto2 for experiment 3.

Measured on the bench on 10 August 2026, camera on a desk pointed at a room
interior, with the ladder verified against EXIF read back off the card. The body
was not measured again in the field.

| | |
|---|---|
| Body | Nikon Z 50, firmware V2.50 |
| Lens | Nikkor DX 16-50 mm |
| Link | USB 2.0, 480M — this body has no USB 3 |
| Tooling | gphoto2 2.5.32, libgphoto2 2.5.33, `ptp2` camlib |

| | |
|---|---|
| `config/z50-all-config.txt` | every settable path, from `--list-all-config`. The reference for what a setting is called |
| `probes/ladder-test.sh` | the throughput harness. Every timing below came from it |
| `probes/logs/` | the run backing those timings |

Regenerate the dump after a firmware or lens change; it needs the body on a
cable.

## Result

The seven-step ladder of experiment 3 runs over USB in **8.2 s**, with every
frame persisted and every shutter speed confirmed in EXIF. Three consecutive
passes gave 8.4, 8.0 and 7.96 s; 21 shots produced 42 objects on the card
(NEF+JPEG at the time), a full 21 of 21.

Per-frame cost after the first invocation of a session is approximately
`max(exposure time, 0.7 s)`. For every step shorter than about 1/2 s the camera,
not the host, is the floor.

| step | 1/2000 | 1/500 | 1/125 | 1/30 | 1/8 | 1/2 | 2 s |
|---|---|---|---|---|---|---|---|
| cost | 670 ms | 750 | 800 | 710 | 820 | 1280 | 2760 |

## Comparison with the Sony

The two bodies behave oppositely on the operations that decide capture
architecture, which is why e03 and e07 are built differently.

| | Sony A7R III | Nikon Z 50 |
|---|---|---|
| `--trigger-capture` persists | 0 of 69 (F01) | 21 of 21 |
| card readable over PTP | no (F08) | yes, full DCIM listing |
| `--set-config` cost | 1.55-2.60 s (F09) | negligible |
| verification | requires Mass Storage replug | `--list-files` and `--show-exif`, live |
| architecture forced | in-camera bracketing, BLE trigger | per-frame host control |

On the Sony, changing a setting was expensive enough to rule out driving the
ladder from the host. On this body the shutter change folds into the capture
process at no measurable cost, so the literal per-frame design works.

## Behaviour to account for

**`capturetarget` defaults to `Internal RAM`.** Captures made in this state never
reach the card. It must be set to `Memory card` at the start of every session and
read back. Whether it survives a power cycle or replug was not tested; assume it
does not.

**`--capture-image-and-download` deletes the card copy.** Observed directly. The
card copy is the backup that matters, so `--keep` is mandatory on any download
path. Triggering without download avoids the question.

**`gvfsd-gphoto2` claims the interface** as soon as the camera appears, producing
`Could not claim interface 0 (Device or resource busy)`, and respawns on demand,
so a single kill is not enough. Scripts start with `pkill -f gvfsd-gphoto2`.

**`expprogram` and `focusmode` are read-only over PTP.** Manual mode and manual
focus at infinity cannot be set from the host. They belong on the physical
checklist, and a script can only read them back and refuse to continue.

## The host clock, not the camera

`uutils coreutils` — now the default `date` on some distributions — silently
ignores the `%3N` width modifier and returns full nanoseconds:

```
$ date +%s%3N
1786370944457837679          # 19 digits, not the 13 of epoch ms
```

Any loop of the form `END=$(( $(date +%s%3N) + SECONDS * 1000 ))` therefore exits
immediately, having fired nothing, and reports success. This was found on the
bench machine on 10 August, two days before the eclipse, in a script that had
worked days earlier — the system had changed underneath it.

Truncating `%N` works on both implementations:

```bash
now_ms() { local t; t="$(date +%s%N)"; printf '%s' "${t:0:13}"; }
```

The current capture scripts do not depend on this: `e03`'s fires a fixed,
pre-counted sequence and uses the clock only for reporting, and `e07a`'s does no
clock arithmetic at all. It is recorded because the failure is silent, the cause
is outside the project, and the check costs one line.

## Not established

- persistence of `capturetarget` across power cycle or replug
- `NEF (Raw)` against `NEF+Normal` for per-frame time — the ladder is
  exposure-bound rather than write-bound, so little difference is expected
- sustained behaviour beyond 26 frames; no full-length rehearsal was run
- battery drain while tethered across a two-hour partial phase
- behaviour of the lens at 16 mm, manually focused — all bench frames were shot
  at 20.5 mm on autofocus
- recovery if USB drops mid-totality
