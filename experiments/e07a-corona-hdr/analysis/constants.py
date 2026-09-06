"""Constants derived from the claim registry. GENERATED -- do not edit.

Regenerate with:  python3 record/verify.py --update

Every value here traces to record/claims.json, and from there to the script
that derives it. The ladder is read from the manifest's EXIF columns, so the
exposure times in code cannot drift from the exposure times that were shot --
which is the point. Editing this file by hand would break that guarantee
silently; `record/verify.py` fails if it is out of step with the registry.
"""

# the bracket, as recorded in the frames themselves
RUNGS = ['ev-06', 'ev-03', 'ev+00', 'ev+03', 'ev+06']
EV_OFFSET = {
    'ev-06': -6,
    'ev-03': -3,
    'ev+00': 0,
    'ev+03': 3,
    'ev+06': 6,
}

SHUTTER_S = {
    'ev-06': 0.00025,
    'ev-03': 0.002,
    'ev+00': 0.016666667,
    'ev+03': 0.125,
    'ev+06': 1.0,
}

# the same, as the camera displays it
SHUTTER = {
    'ev-06': '1/4000',
    'ev-03': '1/500',
    'ev+00': '1/60',
    'ev+03': '1/8',
    'ev+06': '1s',
}

# the frame each rung is aligned against -- chosen by eye, recorded
# in MANIFEST.csv, and load-bearing (see F06)
REFERENCE_FRAME = {
    'ev-06': 'DSC07197.ARW',
    'ev-03': 'DSC07178.ARW',
    'ev+00': 'DSC07179.ARW',
    'ev+03': 'DSC07210.ARW',
    'ev+06': 'DSC07201.ARW',
}

FRAMES_KEPT = {
    'ev-06': 11,
    'ev-03': 11,
    'ev+00': 8,
    'ev+03': 3,
    'ev+06': 7,
}

# stacking: a chosen value, not a measured one -- set by D03,
# which says plainly that it is Siril's default and untested
REJECT = 'rej 3 3'

# capture settings, from EXIF
APERTURE = 8.0
ISO = 400
FOCAL_MM = 500.0
CAMERA = 'ILCE-7RM3'
BURSTS = 12
EV_STEP = 3.0

# eclipse geometry, fitted on the merge (see record/extract/geometry.py).
# The disc is the MOON; the scale below is against the SUN, and the two
# differ by this eclipse's magnitude. Import these -- do not copy them.
DISC_CX = 3912.381
DISC_CY = 2575.893
DISC_R = 508.12
MAGNITUDE = 1.0158
PX_PER_SOLAR_RADIUS = 500.22
EARTH_PX = 9.16

# how far inside the fitted radius the disc is masked -- D06
MASK_FRACTION = 0.985
