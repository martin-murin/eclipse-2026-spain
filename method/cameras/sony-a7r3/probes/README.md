# probes

Scripts that measure the camera and leave a receipt.

A probe needs the camera connected. Its output does not: every probe writes a
log to `logs/`, that log is committed, and `record/extract/camera.py` reads the
log. So `record/verify.py` re-checks these claims on any machine, with no
hardware present — the same trick the eclipse logs use, except a probe can be
re-run. If the camera or a firmware update moves a number, re-running produces
a new log, the claim changes, and verification says so.

That is the whole point. A number in a comment is a memory; a number in a log
someone can regenerate is a measurement.

## The probes

| | link | settles |
|---|---|---|
| `ptp-storage.sh` | USB, 10 s | whether the card is reachable over PTP in PC Remote mode |
| `setconfig-timing.sh` | USB, 2 min | what changing shutter, aperture and ISO costs — with a cheap property as a control, to separate the operation from the transport |
| `capture-timing.sh` | USB, 2 min, **fires** | how long a tethered frame takes and whether it survives, both modes in one session |
| `set-then-capture.sh` | USB, 2 min, **fires** | whether a setting applies to the very next frame, and what attaching it to a capture costs |
| `usb-lens-visibility.sh` | USB, interactive | which lens controls the host can see, if any |
| `usb-aperture-vs-zoom.sh` | USB, interactive | whether the offered aperture tracks the zoom |
| `menu-lock.py` | BLE, interactive | the two menu constraints — attested, because a human has to look at the camera |
| `../ble-doctor.py` | BLE | the link, four layers — writes `ble-link-*.log` on every run |

The two that fire write frames into `scratch/`, which is gitignored, and count
files on this disk rather than trusting what the camera reports — only possible
because `--filename` puts them somewhere known. Delete the directory afterwards.

Each writes `logs/<probe>-<timestamp>.log` and prints where it went. Re-run
freely; the extractor reads the newest log per probe, and old ones stay as
history.

A run that completed but measured the wrong thing goes in `logs/void/`, which
the extractor does not read. See the README there — the reason a probe was
rewritten is worth more than the number it produced.

## The log contract

Anything above `= RESULT =` is for a human. Below it, `key = value`, one per
line, is what the extractor parses. Keep the keys stable — they become claim
names, and a renamed key reads as a deleted claim.

```
# probe    ptp-storage
# started  2026-08-22T17:44:01
# camera   Sony Alpha-A7R III (PC Control)

...whatever the probe wants to show...

= RESULT =
ptp.card_visible = false
ptp.storage_entries = 0
```

## What gets a probe

Each of these existed only as prose — a claim in a markdown file or a comment
in a script, with nothing behind it. `record/` treats that as a memory rather
than a finding, so the choice each time was to write the probe or drop the
claim. Several were dropped, and two were refuted by the probe written to
confirm them.

Not everything in the runbooks deserves a probe. "You can focus past infinity"
is in the lens specification and "focus shifts as the lens cools" is physics;
neither is something this expedition established, and writing them up as
findings with fresh timestamps would make the record look like it discovered
what it merely repeated. Those stay in the runbook, as instructions with a
reason attached. What gets probed is what is specific, checkable, and would be
expensive to get wrong.

`menu-lock.py` cannot be automated: only a person can see whether the menu
opened. It still writes a log, so the attestation is dated and attributable
instead of remembered.
