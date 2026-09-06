"""A minimal FITS reader, so the measurement scripts need no astropy.

FITS is a simple format and it is worth seeing why: an 80-character-per-card
ASCII header padded to a 2880-byte block, then raw big-endian pixels. That is
the whole thing. Sixty lines is enough to read anything Siril writes.
"""
import numpy as np

DTYPES = {8: "u1", 16: ">i2", 32: ">i4", -32: ">f4", -64: ">f8"}


def header(fh):
    """Read 2880-byte blocks of 80-char cards until END."""
    cards = {"HISTORY": []}
    while True:
        block = fh.read(2880)
        if not block:
            raise ValueError("no END card -- not a FITS file?")
        for i in range(0, 2880, 80):
            card = block[i:i + 80].decode("ascii", "replace")
            if card.startswith("END"):
                return cards
            # HISTORY carries no "=", so a keyword-only reader drops it -- and
            # it is where Siril records what it did: the stretch and its
            # parameters, SCNR, the stacking rejection. Kept as a list, in the
            # order written, because the order is the sequence of operations.
            if card.startswith("HISTORY"):
                cards["HISTORY"].append(card[8:].strip())
            elif "=" in card:
                cards[card[:8].strip()] = card[9:].split("/")[0].strip()


def read(path):
    """Return (data, header). Data is float32, shaped (channels, height, width).

    BZERO exists because 16-bit FITS is signed but image data is not: Siril
    writes values offset by 32768 and records the offset here. Adding it back
    is the difference between a corona and noise around zero.
    """
    with open(path, "rb") as fh:
        h = header(fh)
        bitpix = int(h["BITPIX"])
        nx, ny = int(h["NAXIS1"]), int(h["NAXIS2"])
        nz = int(h.get("NAXIS3", 1))
        bzero = float(h.get("BZERO", 0))
        raw = fh.read(nx * ny * nz * abs(bitpix) // 8)
    data = np.frombuffer(raw, dtype=DTYPES[bitpix]).astype(np.float32) + bzero
    return data.reshape(nz, ny, nx), h


def is_float(h):
    """32-bit float FITS is normalised to [0,1]; 16-bit runs 0..65535.

    Stretch parameters are expressed in the data's own units, so they are not
    interchangeable between the two. Always check before reusing numbers.
    """
    return int(h["BITPIX"]) < 0


def sky_stats(data, margin=100, size=900):
    """Median and sigma of a corner well away from the corona.

    Used as the black point reference. The corner is empty sky in every frame
    of this dataset -- the Sun sits off-centre, and the corona does not reach
    the edge even in the +6 EV rung.
    """
    patch = data[:, margin:margin + size, margin:margin + size]
    return float(np.median(patch)), float(patch.std())


def write(path, data, bzero=0.0):
    """Write a 32-bit float FITS that Siril can read back as a sequence frame.

    Deliberately minimal: SIMPLE/BITPIX/NAXIS and nothing else. Siril needs no
    more than this to build a sequence, and a hand-written header is easier to
    trust than a copied one carrying stale keywords from another pipeline.
    """
    data = np.ascontiguousarray(data, dtype=">f4")
    nz, ny, nx = data.shape
    cards = [
        ("SIMPLE", "T"), ("BITPIX", "-32"), ("NAXIS", "3"),
        ("NAXIS1", str(nx)), ("NAXIS2", str(ny)), ("NAXIS3", str(nz)),
        ("BZERO", f"{bzero:.1f}"), ("BSCALE", "1.0"),
    ]
    head = "".join(f"{k:<8}= {v:>20}{'':<50}" for k, v in cards) + f"{'END':<80}"
    head += " " * ((2880 - len(head) % 2880) % 2880)
    with open(path, "wb") as fh:
        fh.write(head.encode("ascii"))
        fh.write(data.tobytes())
        pad = (2880 - (data.nbytes % 2880)) % 2880
        fh.write(b"\0" * pad)
