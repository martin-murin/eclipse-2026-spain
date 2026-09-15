#!/usr/bin/env python3
"""
Verify a MANIFEST.csv against the files it describes.

    python3 record/checks/manifest.py data/e07a-corona-hdr
    python3 record/checks/manifest.py data/*/            # several at once
    python3 record/checks/manifest.py -q data/*/         # one line each

Experiment-agnostic on purpose: it knows nothing about ladders, filter angles
or frame types. It only asks whether what the manifest CLAIMS matches what is
on disk -- so it works for any dataset, and for anyone who never had the
scripts that produced it.

WHAT "VERIFIED" MEANS HERE

Only a manifest column that can be contradicted by the file itself is worth
checking, and only where the manifest actually claims something. A blank cell
is not a pass -- there was simply nothing to test. The report separates the
two, because "197 files verified" is misleading if half the timestamps were
blank. Columns are therefore reported in three groups:

  checked        compared against the file or its EXIF
  not claimed    blank in the manifest, so nothing to contradict
  not checkable  recorded, but nothing in the file could confirm or deny it
                 (burst, rung, session, exclude, notes ... these are human
                 judgements, and are validated by review, not by this script)

Checks
  1. every row's file exists, and every file on disk appears in the manifest
  2. size matches `bytes`
  3. EXIF matches shutter_s / aperture / iso / focal_mm / camera /
     timestamp_camera
  4. required columns present, `file` unique, `frame_type` never blank

Exit code 0 = clean, 1 = problems found.
"""
import csv, glob, os, struct, sys
from collections import Counter, OrderedDict
from datetime import datetime

REQUIRED = ["file", "frame_type", "shutter_s", "aperture", "iso",
            "timestamp_camera", "bytes"]
DATA_EXT = (".arw", ".cr2", ".cr3", ".nef", ".dng", ".raf", ".orf", ".rw2",
            ".mp4", ".mov", ".mts")
STILL_EXT = DATA_EXT[:8]
TOL = 1e-4          # relative tolerance for float comparisons

# Columns this script cannot validate from the file. Listed explicitly so the
# report can say so out loud rather than leaving the reader to assume coverage.
NOT_CHECKABLE = ["experiment", "shutter", "timestamp_true", "clock_offset_s",
                 "burst", "rung", "ev_offset", "session", "source",
                 "exclude", "exclude_reason", "notes"]

# `reference` cannot be checked against the file either -- it records which
# frame a human judged sharpest -- but it CAN be checked for self-consistency,
# which is worth doing: a rung with two references or none silently changes
# what the pipeline aligns on.
BOOLEAN = ["exclude", "reference"]

G, R, Y, D, B, X = "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[1m", "\033[0m"


def exif(path):
    with open(path, "rb") as fh:
        data = fh.read(256 * 1024)
    off = 0
    en = "<" if data[:2] == b"II" else ">"
    out = {}

    def read_ifd(base):
        try:
            n = struct.unpack(en + "H", data[base:base + 2])[0]
        except struct.error:
            return
        for i in range(n):
            e = base + 2 + i * 12
            try:
                tag, typ, cnt = struct.unpack(en + "HHI", data[e:e + 8])
            except struct.error:
                return
            vo = struct.unpack(en + "I", data[e + 8:e + 12])[0]
            if typ == 2 and cnt < 64:
                p = off + vo if cnt > 4 else e + 8
                out[tag] = data[p:p + cnt - 1].decode("ascii", "replace").strip()
            elif typ == 5 and cnt == 1:
                p = off + vo
                if p + 8 <= len(data):
                    a, b = struct.unpack(en + "II", data[p:p + 8])
                    out[tag] = (a, b)
            elif typ == 3:
                # A SHORT occupies the FIRST two bytes of the four-byte value
                # field; the rest is padding. Reading all four as a LONG is
                # harmless little-endian and wrong big-endian, where the value
                # lands in the high half -- ISO 200 read back as 13107200.
                # Sony writes II, Nikon writes MM, so this only surfaced when a
                # second camera's files were checked.
                out[tag] = struct.unpack(en + "H", data[e + 8:e + 10])[0]
            elif typ == 4:
                out[tag] = vo

    try:
        read_ifd(off + struct.unpack(en + "I", data[off + 4:off + 8])[0])
    except struct.error:
        return {}
    if isinstance(out.get(0x8769), int):
        read_ifd(off + out[0x8769])
    return out


def rat(t, tag):
    v = t.get(tag)
    return v[0] / v[1] if isinstance(v, tuple) and v[1] else None


class Field:
    """Tally for one manifest column checked against the file.

    Every row lands in exactly one bucket, so ok + bad + blank + noexif always
    equals the number of rows -- which is what makes the report trustworthy.
    """

    def __init__(self, name, source):
        self.name, self.source = name, source
        self.ok = self.bad = self.blank = self.noexif = 0

    def compare(self, actual, claimed, eq):
        if claimed in (None, ""):
            self.blank += 1
            return None
        if actual is None:
            self.noexif += 1
            return None
        if eq(actual, claimed):
            self.ok += 1
            return None
        self.bad += 1
        return f"{self.name} {actual!r} != manifest {claimed!r}"


def num_eq(a, b):
    try:
        b = float(b)
    except (TypeError, ValueError):
        return False
    return abs(a - b) <= TOL * max(abs(a), abs(b), 1e-9)


def str_eq(a, b):
    return str(a).strip() == str(b).strip()


def time_eq(a, b):
    try:
        return datetime.strptime(a, "%Y:%m:%d %H:%M:%S").isoformat() == b
    except ValueError:
        return False


def check(expdir):
    expdir = expdir.rstrip("/")
    man = os.path.join(expdir, "MANIFEST.csv")
    st = {"problems": [], "rows": 0, "cols": [], "found": 0, "missing": 0,
          "orphans": 0, "types": Counter(), "fields": OrderedDict(),
          "blank_cols": Counter(), "size": None, "stills": 0, "references": {}}
    P = st["problems"]

    if not os.path.exists(man):
        P.append("no MANIFEST.csv")
        return st
    with open(man, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        P.append("MANIFEST.csv is empty")
        return st

    st["rows"] = len(rows)
    st["cols"] = list(rows[0].keys())
    for col in REQUIRED:
        if col not in st["cols"]:
            P.append(f"missing required column: {col}")

    size = Field("bytes", "stat")
    F = st["fields"]
    for n, s in [("shutter_s", "EXIF 0x829A"), ("aperture", "EXIF 0x829D"),
                 ("iso", "EXIF 0x8827"), ("focal_mm", "EXIF 0x920A"),
                 ("camera", "EXIF 0x0110"), ("timestamp_camera", "EXIF 0x9003")]:
        F[n] = Field(n, s)
    st["size"] = size

    listed, seen = set(), set()
    for i, r in enumerate(rows, 2):          # row 1 is the header
        for c in st["cols"]:
            if not (r.get(c) or "").strip():
                st["blank_cols"][c] += 1

        rel = (r.get("file") or "").strip()
        if not rel:
            P.append(f"row {i}: empty file field")
            continue
        norm = os.path.normpath(rel)
        if norm in seen:
            P.append(f"{rel}: listed more than once")
        seen.add(norm)
        listed.add(norm)

        p = os.path.join(expdir, rel)
        if not os.path.exists(p):
            P.append(f"{rel}: MISSING from disk")
            st["missing"] += 1
            continue
        st["found"] += 1
        st["types"][r.get("frame_type") or "(blank)"] += 1
        if not (r.get("frame_type") or "").strip():
            P.append(f"{rel}: blank frame_type")

        msg = size.compare(os.path.getsize(p), r.get("bytes"), str_eq)
        if msg:
            P.append(f"{rel}: {msg}")

        if not p.lower().endswith(STILL_EXT):
            continue
        st["stills"] += 1
        t = exif(p)
        for name, actual, eq in [
                ("shutter_s", rat(t, 0x829A), num_eq),
                ("aperture", rat(t, 0x829D), num_eq),
                ("focal_mm", rat(t, 0x920A), num_eq),
                ("iso", t.get(0x8827), str_eq),
                ("camera", t.get(0x0110), str_eq),
                ("timestamp_camera", t.get(0x9003), time_eq)]:
            if name not in st["cols"]:
                continue
            msg = F[name].compare(actual, r.get(name), eq)
            if msg:
                P.append(f"{rel}: {msg}")

    # --- consistency of the chosen columns -------------------------------
    if "reference" in st["cols"]:
        by_rung = {}
        for r in rows:
            if r.get("frame_type") != "light":
                if (r.get("reference") or "").strip().lower() == "true":
                    P.append(f"{r.get('file')}: reference=true on a "
                             f"{r.get('frame_type')} frame, not a light")
                continue
            key = r.get("ev_offset") or "(none)"
            by_rung.setdefault(key, []).append(r)
        for key, group in sorted(by_rung.items()):
            refs = [r for r in group
                    if (r.get("reference") or "").strip().lower() == "true"]
            names = [r["file"].split("/")[-1] for r in refs]
            if len(refs) > 1:
                P.append(f"EV {key}: {len(refs)} frames marked reference "
                         f"({', '.join(names)}) -- exactly one is expected")
            elif not refs:
                P.append(f"EV {key}: no frame marked reference")
            for r in refs:
                if (r.get("exclude") or "false").strip().lower() == "true":
                    P.append(f"{r['file'].split('/')[-1]}: marked BOTH "
                             f"reference and exclude")
        st["references"] = {k: [r["file"].split("/")[-1] for r in g
                                if (r.get("reference") or "").lower() == "true"]
                            for k, g in sorted(by_rung.items())}

    for col in BOOLEAN:
        if col not in st["cols"]:
            continue
        bad = {(r.get(col) or "").strip() for r in rows}
        bad -= {"true", "false", ""}
        if bad:
            P.append(f"{col}: values must be true/false, found {sorted(bad)}")

    on_disk = set()
    for root, _, files in os.walk(os.path.join(expdir, "raw")):
        for f in files:
            if f.lower().endswith(DATA_EXT):
                on_disk.add(os.path.normpath(
                    os.path.relpath(os.path.join(root, f), expdir)))
    extras = sorted(on_disk - listed)
    st["orphans"] = len(extras)
    for e in extras:
        P.append(f"{e}: on disk but NOT in manifest")
    return st


def report(name, st):
    P = st["problems"]
    head = f"{R}✗{X}" if P else f"{G}✓{X}"
    print(f"\n  {head} {B}{name}{X}")
    if not st["rows"]:
        for p in P:
            print(f"      {R}{p}{X}")
        return

    print(f"    {D}manifest{X}      {st['rows']} rows, {len(st['cols'])} columns")
    miss = f"{R}{st['missing']} missing{X}" if st["missing"] else "0 missing"
    orph = (f"{R}{st['orphans']} unlisted on disk{X}" if st["orphans"]
            else "0 unlisted on disk")
    print(f"    {D}files{X}         {st['found']} found, {miss}, {orph}")

    # One line per checked column: what it was compared against, and the split
    # between matched / mismatched / nothing-claimed.
    print(f"    {D}checked{X}")
    for f in [st["size"]] + list(st["fields"].values()):
        if f.ok + f.bad + f.blank + f.noexif == 0:
            continue
        bits = [f"{G}{f.ok} match{X}"] if f.ok else []
        if f.bad:
            bits.append(f"{R}{f.bad} MISMATCH{X}")
        if f.blank:
            bits.append(f"{Y}{f.blank} not claimed{X}")
        if f.noexif:
            bits.append(f"{Y}{f.noexif} no EXIF{X}")
        print(f"      {f.name:<18} {D}vs {f.source:<12}{X} " + ", ".join(bits))

    if st["types"]:
        t = "  ".join(f"{k} {v}" for k, v in sorted(st["types"].items()))
        print(f"    {D}frame types{X}   {t}")

    blank = [c for c in st["cols"]
             if st["blank_cols"][c] and c not in st["fields"] and c != "bytes"]
    if blank:
        print(f"    {D}blank cells{X}   " + ", ".join(
            f"{c} {st['blank_cols'][c]}/{st['rows']}" for c in blank))

    if st.get("references"):
        shown = "  ".join(f"EV{k}:{v[0].replace('.ARW','')}" if v else f"EV{k}:NONE"
                          for k, v in st["references"].items())
        print(f"    {D}references{X}    {shown}")

    nc = [c for c in NOT_CHECKABLE if c in st["cols"]]
    if nc:
        print(f"    {D}not checkable here (reviewed by hand): {' '.join(nc)}{X}")

    if P:
        print(f"    {R}{len(P)} problem(s){X}")
        for p in P[:40]:
            print(f"      {R}{p}{X}")
        if len(P) > 40:
            print(f"      {D}… and {len(P)-40} more{X}")


args = [a for a in sys.argv[1:] if not a.startswith("-")]
quiet = any(a in ("-q", "--quiet") for a in sys.argv[1:])
bad = 0
for t in (args or ["."]):
    for d in sorted(glob.glob(t)):
        if not os.path.isdir(d):
            continue
        st = check(d)
        name = os.path.basename(d.rstrip("/"))
        if st["problems"]:
            bad = 1
        if quiet:
            mark = f"{R}✗{X}" if st["problems"] else f"{G}✓{X}"
            note = (f"{len(st['problems'])} problems" if st["problems"]
                    else "manifest matches disk")
            print(f"  {mark} {name}  {st['found']} files, {note}")
        else:
            report(name, st)
if not quiet:
    print()
sys.exit(bad)
