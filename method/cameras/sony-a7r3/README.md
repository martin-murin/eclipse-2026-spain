# sony-a7r3

Everything specific to the Sony ILCE-7RM3 as it was used on this expedition:
one body, one lens, driven two ways.

The prefix is the transport, not a library: `ble-` talks to the camera over
Bluetooth Low Energy, `usb-` over gphoto2. Not cosmetic — the two paths have
different capabilities and different failure modes, and most of the camera
findings in `record/` exist because of the difference.

| | when |
|---|---|
| `setup.md` | the runbook — lens, then pairing, then verification |
| `ble-pair.py` | once, ever — registers this laptop in the camera's own list of remotes |
| `ble-doctor.py` | before a session — is the link good, and if not, which layer is red |
| `ble-remote.py` | to shoot — one held press per bracket |
| `usb-check-settings.sh` | before a session — reads every setting back |
| `usb-dump-config.sh` | after a firmware or lens change — regenerates the reference dump |
| `probes/` | to measure the camera and leave a receipt |

## The two paths

**Bluetooth** is how the eclipse was shot (D01). The camera is not in PC Remote
mode: it behaves as though its own shutter button were pressed, writes to its
own card at full speed, and no image data crosses a cable.

**USB / gphoto2** is how the camera is measured and inspected, and both `usb-`
scripts are read-only. It was rejected for capture: frames triggered over USB
are never written to the card (F01), the card is not reachable over PTP anyway
(F08), and every setting change costs ~2.4 s (F09).

## Where things are authoritative

`record/` for what is true, `setup.md` for what to do, `probes/` for how a fact
was established. When the runbook and a finding disagree, the finding is right
and the runbook is stale.
