"""How to talk to Siril.

Siril is an execution engine here: Python decides what to do, Siril does it.
Commands go in over stdin (`siril-cli -s -`), so there are no temporary script
files to manage or leave behind.

Every command is printed before it is sent. That is deliberate -- the console
output reads exactly like the sequence you would type into Siril's own command
line, so you can paste any block into the GUI to debug a stage by hand. The
Python here adds loops and bookkeeping; it does not hide what Siril is doing.
"""
from pathlib import Path
import os
import shutil
import subprocess

FLATPAK = ["flatpak", "run", "--command=siril-cli", "org.siril.Siril"]
NATIVE  = ["siril-cli"]

_binary = None


def binary():
    """Prefer the Flatpak build (1.4.x) over the distro package (1.2.x).

    Override with SIRIL_BIN if you want a specific one, e.g.
        SIRIL_BIN=siril-cli python3 analysis/stack_rungs.py
    """
    global _binary
    if _binary is None:
        if os.environ.get("SIRIL_BIN"):
            _binary = os.environ["SIRIL_BIN"].split()
        elif shutil.which("flatpak") and subprocess.run(
                FLATPAK + ["--version"], capture_output=True).returncode == 0:
            _binary = FLATPAK
        else:
            _binary = NATIVE
    return _binary


def version():
    out = subprocess.run(binary() + ["--version"], capture_output=True, text=True)
    return out.stdout.strip() or out.stderr.strip()


def run(commands, cwd, log=None, quiet=False):
    """Send a list of Siril commands. Returns Siril's output; raises on failure.

    `cwd` becomes Siril's working directory, so every relative path inside the
    commands is resolved against it.
    """
    cwd = Path(cwd)
    cwd.mkdir(parents=True, exist_ok=True)
    script = "\n".join(["requires 1.2.0", *commands]) + "\n"

    if not quiet:
        print(f"    siril [{cwd}]")
        for c in commands:
            print(f"      | {c}")

    p = subprocess.run(binary() + ["-d", str(cwd), "-s", "-"],
                       input=script, capture_output=True, text=True)
    out = p.stdout + p.stderr
    if log:
        (cwd / log).write_text(out)

    if p.returncode != 0:
        raise RuntimeError(f"siril exited {p.returncode}\n{out[-2000:]}")
    errors = [l for l in out.splitlines() if l.lower().startswith("log: error")]
    if errors:
        raise RuntimeError("siril reported errors:\n  " + "\n  ".join(errors))
    return out


def stacked_counts(output):
    """Every 'N images have been stacked' Siril reported, in order."""
    counts = []
    for line in output.splitlines():
        if "images have been stacked" in line:
            counts.append(int(line.split("complete.")[1].split()[0]))
    return counts


def expect_stacked(output, *expected):
    """Assert Siril stacked exactly the frames we asked it to.

    Worth the four lines: a file dialog once picked up 27 of 28 flat-darks and
    nothing complained. Siril will happily stack whatever it was given.
    """
    got = stacked_counts(output)
    if got != list(expected):
        raise AssertionError(f"expected to stack {list(expected)}, siril stacked {got}")
    return got


def link_tree(files, dest):
    """Symlink `files` into an empty directory `dest`.

    Siril builds a sequence from the contents of a directory, so selections
    taken from the manifest have to be materialised as one. Symlinks keep the
    originals untouched and cost no disk.
    """
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for f in files:
        (dest / Path(f).name).symlink_to(f)
    return dest
