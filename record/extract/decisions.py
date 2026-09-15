"""Claims set by a decision, read out of the decision file's `sets:` block.

A third source alongside the manifest and the computed ladder, and the one that
needs justifying. `stack.rejection` is not measured from anything and not
re-derivable from assumptions -- somebody picked it. But a picked number still
has to live in exactly one place, and the decision that picked it is that
place. Extraction here means: re-read the decision document.

What that buys is narrow and worth stating plainly. It does not make the value
right. It makes the value single, attributable, and unable to drift away from
the document that explains it -- a constant in a script cannot be traced back
to a reason, and this can.
"""
import ast
import re
from pathlib import Path

DECISIONS = Path(__file__).resolve().parent.parent / "decisions"


def sets(text):
    """The `sets:` block of a decision's frontmatter, as {key: value}.

    Deliberately not YAML: the block is two levels deep at most and adding a
    parser dependency to read four lines would be the wrong trade.
    """
    m = re.search(r"^sets:\s*$\n((?:[ \t]+\S.*\n)+)", text, re.M)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        key, _, raw = line.strip().partition(":")
        raw = raw.strip()
        try:
            out[key.strip()] = ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            out[key.strip()] = raw
    return out


def claims():
    out = {}
    for f in sorted(DECISIONS.glob("D*.md")):
        text = f.read_text()
        if re.search(r"^status:\s*superseded", text, re.M):
            continue
        for k, v in sets(text).items():
            if k in out:
                raise SystemExit(f"  claim {k!r} set by two decisions")
            out[k] = v
    return out
