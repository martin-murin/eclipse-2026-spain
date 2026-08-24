#!/usr/bin/env python3
"""Do the camera's menu and the shutter work while a BLE remote is connected?

    conda activate astro
    method/cameras/sony-a7r3/probes/menu-lock.py

WHY THIS ONE IS DIFFERENT

  The other probes measure something and write down what they measured. This
  one cannot: whether the MENU button opened the menu is visible only on the
  camera's own screen, and nothing on the host can see it. So the operator
  looks and answers, and the log records who answered and when.

  That makes the result an attestation, not a measurement, and the finding it
  supports says so. The log is still worth writing. An attestation with a date
  and a name beats the same sentence sitting in a comment with neither, and
  re-running it after a firmware update takes two minutes.

WHAT IT ESTABLISHES

  Two constraints that together shaped the whole capture workflow:

    1. the camera does not fire while its menu is open
    2. whether the BLE link, or the card write that follows a burst, blocks
       the menu -- the first run refuted the link half and did not test the
       write half, which is why the states below include it

  Taken together: once you connect, you are committed. Every setting has to be
  final before the link comes up, which is why the settings were all set by
  hand on the body and no script ever changed one.
"""
import asyncio
import getpass
import sys
from datetime import datetime
from pathlib import Path

from bleak import BleakScanner, BleakClient

HERE = Path(__file__).resolve().parent
ADDR = "74:7A:90:0B:FE:5E"
RC = "0000ff01-0000-1000-8000-00805f9b34fb"
FOCUS_DOWN, FOCUS_UP = bytes([0x01, 0x06]), bytes([0x01, 0x07])
SHUTTER_DOWN, SHUTTER_UP = bytes([0x01, 0x09]), bytes([0x01, 0x08])


def ask(question):
    """Yes/no, insisting on one of the two. Nothing here is worth guessing."""
    while True:
        a = input(f"     {question} [y/n] ").strip().lower()
        if a in ("y", "yes"):
            return True
        if a in ("n", "no"):
            return False


async def main():
    print(__doc__.split("WHY THIS ONE")[0])
    dev = await BleakScanner.find_device_by_address(ADDR, timeout=20.0)
    if dev is None:
        sys.exit("  camera not advertising -- turn it on and check pairing")

    notes = []
    async with BleakClient(dev, timeout=25.0) as client:
        w = lambda b: client.write_gatt_char(RC, b, response=True)

        print("\n  A - connected, nothing sent yet")
        menu_while_connected = ask("press MENU on the camera. Did the menu open?")

        print("\n  B - the camera is about to fire. Open the menu FIRST if you can,")
        print("      and leave it open.")
        input("     press ENTER when ready: ")
        await w(FOCUS_DOWN); await asyncio.sleep(0.05)
        await w(SHUTTER_DOWN); await asyncio.sleep(0.6)
        await w(SHUTTER_UP); await asyncio.sleep(0.05)
        await w(FOCUS_UP)
        await asyncio.sleep(2.0)
        fired_in_menu = ask("did the camera take a frame?")

        print("\n  C1 - the camera is still writing that burst to the card.")
        print("       Try the menu NOW, while the access lamp is on.")
        menu_while_writing = ask("did the menu open?")

        print("\n  C2 - wait for the write to finish, then try again")
        for i in range(15, 0, -1):
            print(f"\r     waiting {i:2d}s for the card...", end="", flush=True)
            await asyncio.sleep(1)
        print()
        menu_after_writing = ask("did the menu open?")

        print("\n  C - close the menu, then fire again as a control")
        input("     press ENTER when the menu is closed: ")
        await w(FOCUS_DOWN); await asyncio.sleep(0.05)
        await w(SHUTTER_DOWN); await asyncio.sleep(0.6)
        await w(SHUTTER_UP); await asyncio.sleep(0.05)
        await w(FOCUS_UP)
        await asyncio.sleep(2.0)
        fired_normally = ask("did the camera take a frame?")

    print("\n  D - disconnected")
    menu_after_disconnect = ask("press MENU again. Did the menu open?")
    extra = input("     anything else worth recording? (ENTER to skip) ").strip()
    if extra:
        notes.append(extra)

    if not fired_normally:
        print("\n  !! the control shot failed too, so B proves nothing about the")
        print("     menu. Fix the link and re-run before trusting this log.")

    stamp = datetime.now()
    log = HERE / "logs" / f"menu-lock-{stamp:%Y%m%d-%H%M%S}.log"
    lines = [
        "# probe    menu-lock",
        f"# started  {stamp.isoformat(timespec='seconds')}",
        f"# operator {getpass.getuser()}",
        f"# camera   BLE {ADDR}",
        "#",
        "# Answers below are the operator's observation of the camera body.",
        "# This probe attests; it does not measure.",
        "",
        f"A  menu opened while connected, idle .... {menu_while_connected}",
        f"B  fired while the menu was open ........ {fired_in_menu}",
        f"C1 menu opened while writing to card ... {menu_while_writing}",
        f"C2 menu opened once writing finished ... {menu_after_writing}",
        f"C  fired with the menu closed (control) . {fired_normally}",
        f"D  menu opened after disconnect ......... {menu_after_disconnect}",
    ]
    lines += [f"note: {n}" for n in notes]
    lines += [
        "",
        "= RESULT =",
        f"menu.opens_while_ble_connected = {str(menu_while_connected).lower()}",
        f"menu.fires_while_menu_open = {str(fired_in_menu).lower()}",
        f"menu.opens_while_writing = {str(menu_while_writing).lower()}",
        f"menu.opens_after_writing = {str(menu_after_writing).lower()}",
        f"menu.control_shot_fired = {str(fired_normally).lower()}",
        f"menu.opens_after_disconnect = {str(menu_after_disconnect).lower()}",
        f"menu.attested_by = {getpass.getuser()}",
    ]
    log.write_text("\n".join(lines) + "\n")
    print(f"\n  wrote {log}")


if __name__ == "__main__":
    asyncio.run(main())
