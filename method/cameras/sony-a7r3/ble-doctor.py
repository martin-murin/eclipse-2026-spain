#!/usr/bin/env python
"""
BLE connection doctor -- reports every layer of state, so you never have to
guess whether the camera is really connected and listening.

There are FOUR independent layers, and all four must be green:

  1. adapter        is the laptop's Bluetooth radio up?
  2. advertising    is the camera broadcasting?
  3. OS bond        does BlueZ consider it paired/bonded/trusted?
  4. camera accept  has the CAMERA registered us as a remote commander?

Layer 4 is the one that bites: layers 1-3 can all be green while the camera
silently ignores every command. The only proof of layer 4 is a status
notification arriving when you press the shutter.

LAYER 4 COSTS A FRAME. There is no way around it.

The camera notifies on the status characteristic when the shutter actuates, and
only then -- a half-press writes cleanly and produces silence (F14). Since a
write succeeding proves nothing here (layers 1-3 can be green while the camera
discards everything), the only honest proof is a frame.

  --report   layers 1-3, connects to nothing
  (default)  layers 1-3, plus GATT connect and a half-press that is NOT a test
  --fire     layers 1-4 for real -- takes one frame

An earlier version made the half-press the default proof, on the assumption
that it notifies like a full press. It does not, so that version reported
"the camera has not registered us, go re-pair" against a perfectly healthy
link. Re-pairing costs ten minutes and a trip through the camera menus, and
being told to do it for no reason before an eclipse is worse than being told
nothing.

Usage:
  PY=~/miniconda3/envs/astro/bin/python
  $PY ble-doctor.py                  # health check, no frame
  $PY ble-doctor.py --fire           # health check + one frame
  $PY ble-doctor.py --report         # state only, no connection
"""
import argparse, asyncio, subprocess, sys
from datetime import datetime
from pathlib import Path

from bleak import BleakScanner, BleakClient

HERE = Path(__file__).resolve().parent

ADDR = "74:7A:90:0B:FE:5E"
RC   = "0000ff01-0000-1000-8000-00805f9b34fb"   # remote control (write)
ST   = "0000ff02-0000-1000-8000-00805f9b34fb"   # status (notify)
SONY_MFR = 0x012D

FOCUS = [("half-press down", bytes([0x01, 0x06])),
         ("half-press up",   bytes([0x01, 0x07]))]

SHUTTER = [("half-press down", bytes([0x01, 0x06])),
           ("shutter down",    bytes([0x01, 0x09])),
           ("shutter up",      bytes([0x01, 0x08])),
           ("half-press up",   bytes([0x01, 0x07]))]

OK, NO, WARN = "\033[32m✓\033[0m", "\033[31m✗\033[0m", "\033[33m!\033[0m"


def sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


async def connect_with_retries(target, tries=5):
    """BlueZ hands out a stale handle often enough to be worth retrying.

    Carried over from the old `connect` script, which existed mainly because
    one attempt is not a reliable test of whether the link works.
    """
    last = None
    for n in range(1, tries + 1):
        try:
            c = BleakClient(target, timeout=25.0)
            await c.connect()
            if n > 1:
                print(f"     (connected on attempt {n})")
            return c
        except Exception as e:
            last = e
            if n < tries:
                await asyncio.sleep(2)
    raise last


def write_log(layers, notes):
    """Leave a receipt, so a health check is also evidence.

    Layer 4 is a claim about the camera -- that it keeps its own registry of
    remotes and an OS-level bond is not enough to make it listen. Every run of
    this script tests that claim; without a log every run also forgets it.
    """
    stamp = datetime.now()
    path = HERE / "probes" / "logs" / f"ble-link-{stamp:%Y%m%d-%H%M%S}.log"
    lines = [
        "# probe    ble-link",
        f"# started  {stamp.isoformat(timespec='seconds')}",
        f"# camera   BLE {ADDR}",
        "",
        *notes,
        "",
        "= RESULT =",
        *[f"ble.{k} = {str(v).lower()}" for k, v in layers.items()],
    ]
    path.write_text("\n".join(lines) + "\n")
    print(f"\n  wrote {path.relative_to(HERE)}")


async def main(fire, report_only):
    layers, notes = {}, []
    print("\n=== 1. adapter ===")
    ctl = sh("bluetoothctl", "list")
    layers["adapter_present"] = bool(ctl.strip())
    print(f"  {OK if ctl.strip() else NO} {ctl.strip() or 'no controller found'}")
    rk = sh("rfkill", "list", "bluetooth")
    blocked = "yes" in rk.lower().split("soft blocked:")[-1][:6] if "soft blocked" in rk.lower() else False
    print(f"  {NO if blocked else OK} rfkill: {'BLOCKED' if blocked else 'not blocked'}")

    print("\n=== 2. is the camera advertising? ===")
    devs = await BleakScanner.discover(timeout=10.0, return_adv=True)
    hit = None
    for d, a in devs.values():
        if d.address.upper() == ADDR.upper():
            hit = (d, a); break
    layers["camera_advertising"] = hit is not None
    if hit:
        d, a = hit
        notes.append(f"advertising  {d.address}  {d.name}  rssi={a.rssi}")
        print(f"  {OK} {d.address}  {d.name}  rssi={a.rssi}")
        md = (a.manufacturer_data or {}).get(SONY_MFR)
        print(f"     manufacturer 0x012D: {md.hex(' ') if md else '(absent)'}")
    else:
        print(f"  {NO} not advertising  ({len(devs)} other BLE devices seen)")
        print("     -> camera asleep, or Bluetooth Function is Off")

    print("\n=== 3. OS bond (BlueZ) ===")
    info = sh("bluetoothctl", "info", ADDR)
    layers["os_bonded"] = "Bonded: yes" in info
    if not info.strip():
        print(f"  {NO} BlueZ does not know this device at all (never paired / removed)")
    else:
        for k in ("Name", "Paired", "Bonded", "Trusted", "Connected"):
            line = [l.strip() for l in info.splitlines() if l.strip().startswith(k + ":")]
            if line:
                val = line[0].split(":", 1)[1].strip()
                good = val in ("yes",) or k == "Name"
                print(f"  {OK if good else NO} {k}: {val}")

    if report_only:
        print("\n  --report: stopping before layer 4, nothing was connected\n")
        layers["camera_accepts_us"] = None
        notes.append("layer 4 not tested (--report)")
        write_log(layers, notes)
        return

    print("\n=== 4. does the CAMERA accept us? ===")
    if not hit and "Connected: yes" not in info:
        print(f"  {WARN} cannot test -- camera not reachable")
        layers["camera_accepts_us"] = None
        notes.append("layer 4 not tested (camera unreachable)")
        write_log(layers, notes)
        return

    # bluetoothd holding the link stops advertising; drop it so bleak can connect
    if "Connected: yes" in info:
        sh("bluetoothctl", "disconnect", ADDR)
        await asyncio.sleep(3)

    target = await BleakScanner.find_device_by_address(ADDR, timeout=15.0) or ADDR
    c = None
    try:
        # connect_with_retries has already connected the client, so this must
        # NOT be wrapped in `async with` -- that calls connect() a second time
        # and bleak rejects it with "Client is already connected".
        c = await connect_with_retries(target)
        print(f"  {OK} GATT connected")
        got = []

        def on_status(_h, data: bytearray):
            got.append(bytes(data))
            print(f"     \033[36m[camera] {data.hex(' ')}\033[0m")

        try:
            await c.start_notify(ST, on_status)
            print(f"  {OK} subscribed to status characteristic")
        except Exception as e:
            print(f"  {NO} cannot subscribe to status: {e}")

        seq = SHUTTER if fire else FOCUS
        what = "full shutter" if fire else "half-press (writes only, proves nothing)"
        print(f"\n  sending one {what}...")
        for name, payload in seq:
            try:
                await c.write_gatt_char(RC, payload, response=True)
                print(f"     {OK} {name:<16} {payload.hex(' ')}")
            except Exception as e:
                print(f"     {NO} {name:<16} {e}")
            await asyncio.sleep(0.05)

        print("\n  waiting 3 s for the camera to report back...")
        await asyncio.sleep(3.0)

        print()
        layers["proof"] = "shutter" if fire else "none"
        if not fire:
            # Silence here is expected and means nothing -- see F14. Reporting
            # it as a layer 4 failure is how this script used to lie.
            layers["camera_accepts_us"] = None
            notes.append("layer 4 not tested (no --fire); writes accepted")
            print(f"  {WARN} layer 4 NOT TESTED")
            print("     The writes were accepted, which proves only that the link")
            print("     is open -- the camera discards commands just as quietly")
            print("     when it has not registered us. Re-run with --fire to")
            print("     actually test it, at the cost of one frame.")
        elif got:
            layers["camera_accepts_us"] = True
            notes.append(f"layer 4 probed with a shutter; "
                         f"{len(got)} status notification(s)")
            print(f"  {OK} CAMERA RESPONDED -- {len(got)} status notification(s)")
            print("     Layer 4 is GREEN. The camera accepts us as a remote.")
        else:
            layers["camera_accepts_us"] = False
            notes.append("layer 4 probed with a shutter; silence")
            print(f"  {NO} SILENCE -- camera received the writes and ignored them")
            print("     Layer 4 is RED. The camera has not registered us as a")
            print("     remote commander. Re-pair while confirming ON THE CAMERA")
            print("     (see setup.md).")
    except Exception as e:
        print(f"  {NO} connect failed: {e}")
        layers["camera_accepts_us"] = False
        notes.append(f"connect failed: {e}")
    finally:
        if c is not None and c.is_connected:
            await c.disconnect()

    # The point of recording layers 3 and 4 together: the interesting state is
    # os_bonded true with camera_accepts_us false, which is the camera keeping
    # its own registry and this laptop not being in it.
    write_log(layers, notes)


ap = argparse.ArgumentParser(description="Check the BLE link to the camera.")
ap.add_argument("--fire", action="store_true",
                help="actually test layer 4 -- takes one frame, and is the "
                     "only way to test it at all")
ap.add_argument("--report", action="store_true",
                help="layers 1-3 only; connect to nothing")
a = ap.parse_args()
asyncio.run(main(a.fire, a.report))
