#!/usr/bin/env python3
"""Verify the repository against itself.

    python3 record/verify.py              check everything
    python3 record/verify.py --update     re-derive claims and rewrite the registry
    python3 record/verify.py --claims     print the current claim values

Exit 0 clean, 1 on any problem.

WHAT A CLAIM IS

  Every number this project relies on, with a source that can produce it again.
  Two kinds, distinguished only by where the source looks:

    extracted   re-read from archived evidence -- the manifest's EXIF columns,
                a capture log. The eclipse happened once, so these can never be
                recomputed; but the evidence is frozen, so they can be re-read.

    computed    re-derived by a script from stated assumptions. Change the
                assumption and the number moves, which is the point.

  There is deliberately no third kind for "written down at the time with no
  surviving artefact". A number with no source is not a claim; it is a memory.

  Re-derivation IS the receipt. Input hashing would add bookkeeping to guard
  computations that take milliseconds -- and re-deriving is the stronger check
  anyway, since it catches a changed script as well as a changed input.

WHAT IS CHECKED

  1. every claim in the registry still derives to the same value
  2. no derivable claim is missing from the registry  (drift in the other
     direction -- MIMIC's lesson: incompleteness is a failure, not a gap)
  3. every finding and decision cites claims that exist
  4. every decision has the fields its `basis` requires
  5. constants.py still matches the registry
  6. the manifest matches the files on disk  (checks/manifest.py)
"""
import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORD = ROOT / "record"
REGISTRY = RECORD / "claims.json"
EXTRACT = RECORD / "extract"

G, R, Y, D, X = "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[0m"


def collect():
    """Run every extractor and merge what they emit."""
    out, seen = {}, {}
    for f in sorted(EXTRACT.glob("*.py")):
        if f.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if not hasattr(mod, "claims"):
            continue
        for k, v in mod.claims().items():
            if k in out:
                raise SystemExit(f"  claim {k!r} emitted by both "
                                 f"{seen[k]} and {f.name}")
            out[k], seen[k] = v, f.name
    return out, seen


CONSTANTS = ROOT / "experiments" / "e07a-corona-hdr" / "analysis" / "constants.py"

CONST_HEADER = '''"""Constants derived from the claim registry. GENERATED -- do not edit.

Regenerate with:  python3 record/verify.py --update

Every value here traces to record/claims.json, and from there to the script
that derives it. The ladder is read from the manifest's EXIF columns, so the
exposure times in code cannot drift from the exposure times that were shot --
which is the point. Editing this file by hand would break that guarantee
silently; `record/verify.py` fails if it is out of step with the registry.
"""
'''


def render_constants(c):
    """The claims the analysis code actually needs, as a Python module."""
    rungs = c["ladder.rungs"]
    lines = [CONST_HEADER,
             "# the bracket, as recorded in the frames themselves",
             f"RUNGS = {rungs!r}",
             "EV_OFFSET = {"]
    for r in rungs:
        lines.append(f"    {r!r}: {int(r[2:]):d},")
    lines += ["}", "", "SHUTTER_S = {"]
    for r in rungs:
        lines.append(f"    {r!r}: {c[f'ladder.{r}.shutter_s']!r},")
    lines += ["}", "", "# the same, as the camera displays it", "SHUTTER = {"]
    for r in rungs:
        lines.append(f"    {r!r}: {c[f'ladder.{r}.shutter']!r},")
    lines += ["}", "",
              "# the frame each rung is aligned against -- chosen by eye, recorded",
              "# in MANIFEST.csv, and load-bearing (see F06)",
              "REFERENCE_FRAME = {"]
    for r in rungs:
        k = f"ladder.{r}.reference_frame"
        if k in c:
            lines.append(f"    {r!r}: {c[k]!r},")
    lines += ["}", "",
              "FRAMES_KEPT = {"]
    for r in rungs:
        lines.append(f"    {r!r}: {c[f'ladder.{r}.frames_kept']!r},")
    lines += ["}", "",
              "# stacking: a chosen value, not a measured one -- set by D03,",
              "# which says plainly that it is Siril's default and untested",
              f"REJECT = {c['stack.rejection']!r}",
              "",
              "# capture settings, from EXIF",
              f"APERTURE = {c['capture.aperture']!r}",
              f"ISO = {c['capture.iso']!r}",
              f"FOCAL_MM = {c['capture.focal_mm']!r}",
              f"CAMERA = {c['capture.camera']!r}",
              f"BURSTS = {c['capture.bursts']!r}",
              f"EV_STEP = {c['ladder.ev_step']!r}",
              "",
              "# eclipse geometry, fitted on the merge (see record/extract/geometry.py).",
              "# The disc is the MOON; the scale below is against the SUN, and the two",
              "# differ by this eclipse's magnitude. Import these -- do not copy them.",
              f"DISC_CX = {c['disc.cx']!r}",
              f"DISC_CY = {c['disc.cy']!r}",
              f"DISC_R = {c['disc.r_px']!r}",
              f"MAGNITUDE = {c['eclipse.magnitude']!r}",
              f"PX_PER_SOLAR_RADIUS = {c['disc.px_per_solar_radius']!r}",
              f"EARTH_PX = {c['disc.earth_px']!r}",
              "",
              "# how far inside the fitted radius the disc is masked -- D06",
              f"MASK_FRACTION = {c['mask.fraction']!r}",
              ""]
    return "\n".join(lines)


def same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)))
    return a == b


def cited_keys(text, namespaces):
    """Claim keys referenced in prose, written as `key` in backticks.

    Restricted to known claim namespaces, or every `script.py` in a docstring
    reads as a citation -- which is how this first reported F06 citing a
    non-existent claim called `manifest.py`.
    """
    out = set()
    for m in re.findall(r"`([A-Za-z0-9_+\-]+(?:\.[A-Za-z0-9_+\-.]+)+)`", text):
        if m.split(".")[0] in namespaces:
            out.add(m)
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--claims", action="store_true")
    ns = ap.parse_args(argv)

    derived, source = collect()
    if ns.claims:
        for k in sorted(derived):
            print(f"  {k:44} {derived[k]}")
        return 0

    problems = []
    namespaces = {k.split('.')[0] for k in derived}

    if ns.update or not REGISTRY.exists():
        REGISTRY.write_text(json.dumps(
            {"claims": {k: {"value": derived[k], "source": f"record/extract/{source[k]}"}
                        for k in sorted(derived)}}, indent=2) + "\n")
        print(f"  registry written: {len(derived)} claims")
        CONSTANTS.write_text(render_constants(derived))
        print(f"  constants written: {CONSTANTS.relative_to(ROOT)}")
        if ns.update:
            return 0

    reg = json.loads(REGISTRY.read_text())["claims"]
    for k, rec in reg.items():
        if k not in derived:
            problems.append(f"{k}: in registry but no longer derivable")
        elif not same(rec["value"], derived[k]):
            problems.append(f"{k}: registry {rec['value']!r} != derived {derived[k]!r}")
    for k in derived:
        if k not in reg:
            problems.append(f"{k}: derivable but missing from the registry")
    print(f"  claims      {len(reg)} in registry, {len(derived)} derived")

    # findings and decisions: cited claims must exist; decisions need their fields
    for kind in ("findings", "decisions"):
        d = RECORD / kind
        if not d.exists():
            continue
        n, opened = 0, []
        for f in sorted(d.glob("[FD]*.md")):
            n += 1
            txt = f.read_text()
            # An open finding is allowed to name the claim it is waiting for --
            # that is the point of naming it. Citing a claim that does not exist
            # is only an error once the entry asserts it has one.
            pending = bool(re.search(r"^status:\s*open", txt, re.M))
            if kind == "findings":
                # An open finding is waiting on evidence. Once the probe has run
                # and the claim exists, leaving it open understates the record --
                # so having the evidence and not saying so is itself a problem.
                is_open = re.search(r"^status:\s*open", txt, re.M)
                probe = re.search(r"probes/([a-z0-9-]+)\.(?:sh|py)", txt)
                if is_open:
                    opened.append(f.name)
                    ran = probe and any(
                        k.startswith(f"camera.{probe.group(1).split('-')[0]}")
                        for k in derived)
                    # `awaiting:` is how an entry says why evidence that exists
                    # does not yet settle it -- a probe that measured the wrong
                    # thing is still an unsettled finding, not a settled one.
                    if ran and "awaiting:" not in txt:
                        problems.append(
                            f"{f.name}: status open, but {probe.group(1)} has run "
                            f"and its claims exist -- settle it, or add "
                            f"`awaiting:` saying what is still missing")
            for key in cited_keys(txt, namespaces):
                if key not in derived and not pending:
                    problems.append(f"{f.name}: cites unknown claim `{key}`")
            if kind == "decisions":
                basis = re.search(r"^basis:\s*(\w+)", txt, re.M)
                if not basis:
                    problems.append(f"{f.name}: no `basis:` field")
                elif basis.group(1) == "attested" and "attested_by:" not in txt:
                    problems.append(f"{f.name}: basis attested but no `attested_by:`")
                elif basis.group(1) == "default" and "revisit:" not in txt:
                    problems.append(f"{f.name}: basis default but no `revisit:` "
                                    f"-- an unexamined value must say what "
                                    f"would settle it")
        tail = f"  ({len(opened)} open, awaiting evidence)" if opened else ""
        print(f"  {kind:11} {n} entries{tail}")

    if CONSTANTS.exists():
        if CONSTANTS.read_text() != render_constants(derived):
            problems.append(f"{CONSTANTS.name}: out of step with the registry "
                            f"-- run `python3 record/verify.py --update`")
        else:
            print(f"  constants   in step with the registry")
    else:
        problems.append("constants.py missing -- run with --update")

    cm = RECORD / "checks" / "manifest.py"
    if cm.exists():
        for data in sorted((ROOT / "data").glob("*/MANIFEST.csv")):
            r = subprocess.run([sys.executable, str(cm), "-q", str(data.parent)],
                               capture_output=True, text=True)
            print("  " + r.stdout.strip().replace("\n", "\n  "))
            if r.returncode:
                problems.append(f"{data.parent.name}: manifest check failed")

    if problems:
        print(f"\n  {R}VERIFY FAILED — {len(problems)} problem(s){X}")
        for p in problems[:40]:
            print(f"    {R}{p}{X}")
        return 1
    print(f"\n  {G}VERIFY OK{X}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
