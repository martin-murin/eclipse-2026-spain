# Setting up the rig

Lens first, then the Bluetooth link, then verify. In that order — pairing needs
you standing at the camera, and you do not want to be reaching past a focused
lens to do it.

What is true about this camera is in `record/findings/`. This is what to *do*.
If the two disagree, the findings are right and this file is stale.

---

# Lens — Tamron 150-500mm f/5-6.7 Di III VC VXD

## The three switches

| Switch | Set to | Why |
|---|---|---|
| **VC ON/OFF** | **OFF** | it fights a tracked mount — see below |
| **AF / MF** | **MF** | the lens switch is authoritative, not the camera setting |
| **Focus limiter** | **∞–15m** | the Sun is at infinity; the near range is dead weight |

Only the AF/MF switch is visible over USB, and only through two unlabelled
properties (F15). VC, zoom and the limiter cannot be checked from the laptop at
all — look at the lens.

**VC off** because on a tripod or tracked mount a stabiliser hunts for motion
that is not there, injects slow drift, and **shifts framing between frames** —
which is exactly what breaks an HDR merge, where every rung must land on the
same pixels. It also draws battery continuously. Standard practice for tripod
astrophotography, not a Tamron quirk.

**Focus limiter to ∞–15m** for a second reason beyond avoiding AF hunt: on a
focus-by-wire lens the same ring rotation then covers a smaller distance range,
so you get finer control exactly where you need it.

## Focus

**Infinity is not at the hard stop.** This lens focuses *past* infinity to allow
for thermal expansion, so racking to the end leaves you soft. At 500 mm on 42 MP
the depth of focus is tiny and it shows immediately as a soft corona.

1. Solar filter **on**. Point at the Sun.
2. `gphoto2 --set-config /main/actions/focusmagnify=1` for magnified live view
   (`focusmagnifyup` / `down` / `left` / `right` to pan).
3. Focus on the **limb** — the sharpest edge available. A bright star if the sky
   is dark enough.
4. Tape the ring and note the position.

**Re-check late.** Focus shifts as the lens cools and you are shooting into a
sunset, so the temperature falls throughout the partial phase. Re-verify in
magnified live view as late before C2 as is safe.

## ⚠️ Check the lens firmware

Tamron's notice of 2024-03-14 names the **150-500mm F/5-6.7 Di III VC VXD
(A057)** among three lenses where **the focus position moves when AF assist is
off and the focus ring is turned** — which is exactly how this lens is focused
here. Fixed in a firmware update released shortly after. Check the version
before the next outing.

<https://www.tamron.com/global/consumer/support/news/detail/20240314172034.html>

## The aperture tells you the focal length — but only on the camera

On a variable-aperture zoom the widest available f-number moves with the zoom,
so if the body offers f/5 you are not at 500 mm, where the lens opens only to
f/6.7. Useful as a sanity check on the camera's own display.

It does **not** work over USB: gphoto2 advertises the full f/1–f/64 range at
both ends of the zoom (F12, and `probes/usb-aperture-vs-zoom.sh`). Do not build
a check on it.

---

# Bluetooth — pairing from scratch

Needed once, and after anything resets the camera's network settings. Steps 4–6
need you standing at the camera.

**The critical fact:** the camera keeps its *own* registry of paired remotes,
separate from the laptop's Bluetooth bond. Both must exist. A green bond on the
laptop with nothing in the camera's list looks identical to success right up
until every command is silently ignored.

### 1. Clear the laptop's bond
```bash
bluetoothctl remove 74:7A:90:0B:FE:5E
```
Harmless if it says the device is unknown.

### 2. Clear the camera's registry
```
MENU → Network → Bluetooth Settings → Reset Bluetooth Setting
```
**Also unpair the phone** — α-Remote and Android Bluetooth settings both. The
body bonds with one remote at a time and the phone will block the laptop.

### 3. Turn things on, IN THIS ORDER
```
MENU → Network → Bluetooth Settings → Bluetooth Function → On
MENU → Network → Bluetooth Rmt Ctrl  → On      ← before pairing, not after
```
If `Bluetooth Rmt Ctrl` is Off when you pair, the camera files the laptop as a
smartphone for location sync rather than as a remote, and remote commands are
accepted and ignored.

### 4. Camera into pairing mode
```
MENU → Network → Bluetooth Settings → Pairing
```
Leave the screen up. Stay at the camera.

### 5. Start pairing from the laptop
```bash
~/miniconda3/envs/astro/bin/python ble-pair.py
```

### 6. ⚠️ Accept the prompt ON THE CAMERA
Within a few seconds the camera asks whether to pair. **Press the centre
button.** This is the step that fails: the prompt is brief, and if it is missed
the camera never registers the laptop.

### 7. Verify on the camera
`MENU → Network → Bluetooth Settings` should now list a paired device. If it
lists nothing, step 6 did not take — start again from 1.

### 8. Verify from the laptop
```bash
~/miniconda3/envs/astro/bin/python ble-doctor.py --fire
```
`--fire` is not optional here. The camera only reports back when the shutter
actuates, so a check that does not take a frame cannot tell a working link from
a dead one (F14). Success is `CAMERA RESPONDED` and a shutter you hear.

## If it still fails

- **Camera asleep** — it stops advertising. `MENU → Setup → Power Save Start Time → Off`
- **Phone still bonded** — unpair completely, on both phone and camera
- **USB plugged in** — unplug it; PC Remote and the BLE remote conflict
- **bluetoothd holding the link** — the camera stops advertising while
  connected, and the scripts drop that link themselves before connecting

---

# Everyday use, once paired

```bash
PY=~/miniconda3/envs/astro/bin/python

$PY ble-doctor.py                 # layers 1-3, no frame — does not test the link
$PY ble-doctor.py --fire          # the real check, costs one frame
$PY ble-remote.py --addr 74:7A:90:0B:FE:5E --test     # one ladder, 5 frames
$PY ble-remote.py --addr 74:7A:90:0B:FE:5E            # arm, ENTER, run

./usb-check-settings.sh           # read every setting back (USB, read-only)
```

Frames land on the **card only** — the card is not reachable over PTP (F08), so
offload with a card reader.
