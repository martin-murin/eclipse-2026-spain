"""Translation-only alignment: measure a shift, apply a shift.

Shared by the stacking step (frames within a rung) and the shift step (rungs
against each other). Both used to carry their own copy, which is how a sign
convention once diverged between the check and the application.

CROSS-CORRELATION, NOT PHASE CORRELATION

  Siril's Image Pattern Alignment is documented as "cross correlation in the
  spatial domain", and the distinction turned out to matter. Phase correlation
  whitens the spectrum -- divides by magnitude -- so noise counts as much as
  signal, and on the two brightest rungs it picked the wrong peak: fitted disc
  centres landed 17 px apart against Siril's 3 px. Masking the disc or shrinking
  the window changed nothing, because the region was never the problem.

  Plain cross-correlation weights by signal power. It reproduces Siril to
  within 1 px, and on the automated stacks beats it: 1.1 px against 3.0.

  Note the sign convention is opposite to the whitened version.
"""
import numpy as np


def prep(g, sl):
    a = np.log1p(np.clip(g[sl], 0, None)).astype(np.float32)
    return a - a.mean()


def selection(shape):
    """Half the width, half the height, centred: a quarter of the frame."""
    h, w = shape
    return (slice(h // 4, h // 4 + h // 2), slice(w // 4, w // 4 + w // 2))


def xcorr_shift(a, b):
    """(dy, dx) such that move(b, dy, dx) lines up with a.

    NO spectral whitening -- that is the difference from phase correlation and
    the reason this one works. Note the sign convention is opposite to the
    whitened version; conflating them made a correct answer look like an exact
    disagreement.
    """
    F = np.fft.rfft2(a) * np.conj(np.fft.rfft2(b))
    c = np.fft.irfft2(F, s=a.shape)
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    if dy > a.shape[0] // 2:
        dy -= a.shape[0]
    if dx > a.shape[1] // 2:
        dx -= a.shape[1]
    return int(dy), int(dx)


def move(a, dy, dx):
    """Shift the last two axes, filling vacated edges with zero.

    The ONLY place a shift is applied, here and in the merge. An earlier
    version had the check and the application disagree about sign: the
    residual test passed while the stacks were pushed further apart.
    """
    out = np.zeros_like(a)
    ny, nx = a.shape[-2], a.shape[-1]
    ys = slice(max(0, -dy), ny - max(0, dy)); xs = slice(max(0, -dx), nx - max(0, dx))
    yd = slice(max(0, dy), ny - max(0, -dy)); xd = slice(max(0, dx), nx - max(0, -dx))
    out[..., yd, xd] = a[..., ys, xs]
    return out

