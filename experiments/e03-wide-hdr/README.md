# e03-wide-hdr

A Nikon Z 50 at 16 mm on a fixed tripod, firing a pre-counted 21-round
sequence through totality: 93 frames stepping 1/2000 s to 2 s, with full
seven-step ladders at the open, at mid-totality and at the close. The corona in
a landscape, wide enough to hold both.

The frames were recorded and uploaded to the club's Drive by the member who
operated the camera. **They are out of focus and cannot be used. No analysis is
planned.**

## What is known about why

Nothing is measured here — the frames are not held in this repository and the
judgement on them is the operator's, not one made from the data.

That said, the failure has an obvious candidate, and it was written down in
advance. From `method/cameras/nikon-z50/README.md`:

> `expprogram` and `focusmode` are read-only over PTP. Manual mode and manual
> focus at infinity cannot be set from the host. They belong on the physical
> checklist, and a script can only read them back and refuse to continue.

Focus was the one setting on this rig that the capture script could neither set
nor verify. `capture/eclipse` stops and asks the operator to confirm by hand
that focus is manual, locked at infinity and the ring taped; there was no way
for it to check. Every other parameter in the sequence was driven and read back
over USB.

This is a candidate, not a finding. A 16 mm lens at f/5.6 has deep focus and
would need to be well off infinity to soften a whole night's frames, so
something else — an autofocus hunt between frames, a knocked ring, a
mis-taped stop — is equally possible. Confirming it needs the frames.

## What survives

The capture work stands on its own and was ported here before the frames were
seen.

| | |
|---|---|
| `capture/eclipse` | the script that ran, mode 555 |
| `capture/settings.md` | the sequence, the ladder, the measured cost per step |
| `method/cameras/nikon-z50/` | the body's behaviour over USB, its config dump, the throughput probe |

The Z 50 turned out to be a much better tethered camera than the Sony of e07:
the ladder runs in 8.2 s, every frame persisted, `--set-config` costs
essentially nothing. If the same body comes to another eclipse, that work is
done and the sequence is ready to run.

The one change it needs is on the checklist rather than in the code.
