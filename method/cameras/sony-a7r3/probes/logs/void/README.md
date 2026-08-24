# void

Probe runs that produced a number but not a result.

The extractor globs `logs/*.log`, so nothing here is read and nothing here
becomes a claim. That is the point: a run can complete, exit zero and write a
tidy `= RESULT =` block while measuring the wrong thing, and there needs to be
somewhere to put it that is neither the record nor the bin.

Deleting them would be worse. A void run is the evidence for why a probe was
changed, and the first question about any rewritten probe is what it got wrong
before.

| run | why |
|---|---|
| `usb-focus-survives-sleep-20260823-145726.log` | died before measuring anything: `focus_sharpness.py` needs PIL and numpy, and no single interpreter on this machine has both. The probe now finds one instead of trusting `python3`. |
| `usb-focus-survives-sleep-20260823-175032.log` | reported focus changed over sleep, on sharpness rising 84 → 128. Focus loss cannot sharpen a frame; the camera shifted when hands came off it. Both values were also very low — a weak target that barely cleared the probe's own floor. The probe now takes three frames a side, measures its own spread, and voids any run where sharpness rises. |

## The whole line of inquiry, dropped 2026-08-23

`usb-focus-survives-sleep.sh` and `focus_sharpness.py` are gone. Both runs above
were chasing a claim in the lens runbook that auto-sleep loses manual focus,
and
the claim does not survive contact:

- **The camera does not sleep while powered over USB.** Sony's power-save does
  not engage when the body is drawing power from the port, whatever the menu
  says. So the 180 s wait was 180 s of an awake camera, and neither run could
  have detected the effect had it existed.
- **Focus-by-wire lenses on Sony E-mount return to the set distance on
  power-up.** Steppers without a position sensor do have to home themselves,
  but that is not the general case here.

The logs stay because they are the record of two probe bugs worth remembering —
the interpreter that had PIL but not numpy, and a metric that reported a change
when the tripod moved. The probe goes because it was built to disprove
something nobody had evidence for, and no amount of rigour makes that worth a
camera session.
