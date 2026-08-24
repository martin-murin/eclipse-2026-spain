#!/usr/bin/env python3
"""Print `filename<TAB>shutter_seconds` for each ARW/JPEG given.

Small on purpose. The probe next door needs one number per frame and there is
no exiftool on this box; `method/lib/exif-summary.sh` reads the same tag but
prints a table for humans, which is the wrong shape to compare against a list
of requested values.
"""
import struct
import sys


def exif_tags(path):
    with open(path, "rb") as fh:
        data = fh.read(256 * 1024)
    off = 0
    if data[:2] == b"\xff\xd8":                    # JPEG: locate APP1
        i = 2
        while i < len(data) - 4 and data[i] == 0xFF:
            size = struct.unpack(">H", data[i + 2:i + 4])[0]
            if data[i + 1] == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
                off = i + 10
                break
            i += 2 + size
        if not off:
            return {}
    endian = "<" if data[off:off + 2] == b"II" else ">"
    tags = {}

    def ifd(base):
        try:
            n = struct.unpack(endian + "H", data[base:base + 2])[0]
        except struct.error:
            return
        for k in range(n):
            e = base + 2 + k * 12
            try:
                tag, typ, cnt = struct.unpack(endian + "HHI", data[e:e + 8])
            except struct.error:
                return
            val = struct.unpack(endian + "I", data[e + 8:e + 12])[0]
            if typ == 5 and cnt == 1:              # RATIONAL, stored at offset
                p = off + val
                if p + 8 <= len(data):
                    tags[tag] = struct.unpack(endian + "II", data[p:p + 8])
            else:
                tags[tag] = val

    ifd(off + struct.unpack(endian + "I", data[off + 4:off + 8])[0])
    if 0x8769 in tags:                             # the Exif sub-IFD
        ifd(off + tags[0x8769])
    return tags


for p in sys.argv[1:]:
    t = exif_tags(p)
    v = t.get(0x829A)                              # ExposureTime
    s = f"{v[0] / v[1]:.8f}" if isinstance(v, tuple) and v[1] else "?"
    print(f"{p.split('/')[-1]}\t{s}")
