# e01-polarimetry — analysis

28 lights from a Nikon D3200 at 600 mm, f/16, ISO 200, behind a linear
polariser turned 45 degrees between four sets. Each set is a seven-rung ladder,
1/2000 s to 1/30 s. 20:30:30-20:31:29 true time.

```
01_convert.py     NEF -> CFA FITS through Siril            out/cfa/
02_lobes.py       polariser angle of each set              measurements/lobes.json
                                                           out/figures/lobes.png
03_register.py    the Moon's motion against the Sun        measurements/registration.json
04_stokes.py      I, Q, U and the polarisation             measurements/polarisation.json
                                                           out/stokes.npz
05_density.py     electron density and temperature, from pB  measurements/density.json
06_e07a.py        geometry of e01 on e07a's exported corona  measurements/e07a-match.json
renders/profiles.py                                        out/figures/profiles.png
renders/tangential.py                                      out/figures/tangential.png
renders/vectors.py                                         out/figures/vectors.png
renders/polar.py                                           out/figures/polar.png
renders/density.py                                         out/figures/density.png

common.py         paths, frames, darks, Moon fit, constants
```

Position angles are image angles, counterclockwise from up. Nothing calibrates
the camera against solar north; the polarisation is measured relative to the
tangent to the limb, which the image defines.

## Signal

Only 1/30, 1/60 and 1/125 s carry corona. At 1/30 s the corona is about 28 DN
per pixel at 1.1 solar radii and 0.5 DN at 2 solar radii, against a 12-bit
range. The four shorter rungs are read noise and hot pixels, and the prominence.

## Calibration

| | |
|---|---|
| darks | 4 per rung, one per set; meaned per rung; 50 min after totality, effectively bias at <= 1/30 s |
| hot pixels | > 5 DN in the mean of all darks; excluded |
| flats | none; a flat fixed to the camera cancels from p and the polarisation angle |
| Bayer | RGGB in camera orientation; each cell binned to one superpixel, 2.78 arcsec |

The camera clips its black level at zero. A dark pixel reads 0 about 70 per
cent of the time, and the mean of a faint pixel responds at roughly half rate.
`04_stokes.py` inverts a clipped, rounded Gaussian on 8 x 8 superpixel bin
means, per Bayer plane:

| | |
|---|---|
| read noise | 0.91-1.13 DN by plane, from the darks |
| pedestal | -0.12 to +0.08 DN by plane, from the darks |
| gain | 3.05 e-/DN, photon transfer on G1 - G2 in the lights |

Checked by 1/30 s against 1/60 s per unit time, which should be 1.000 at every
level: 0.95-1.03 after the inversion, 1.06-1.08 without it. The residual 5 per
cent dip at 0.3-2.5 DN per pixel is unexplained and is the main systematic on p
below 2 solar radii (+/-0.02).

## Polariser angles

Measured from the lobes the K-corona's tangential polarisation produces behind
a linear polariser. Each set is divided by the mean of all four, which removes
the corona's own structure, and a second harmonic in position angle is fitted.

| set | true time (1/30 s) | axis PA |
|---|---|---|
| 1 | 20:30:40 | 179.8 |
| 2 | 20:30:54 | 43.5 |
| 3 | 20:31:13 | 90.5 |
| 4 | 20:31:29 | 132.9 |

Agreement between the 1/30 and 1/60 s rungs and between three annuli is about
1 degree. The steps, 43.7, 47.0 and 42.4 degrees, differ from 45 by more than
that and are taken as the click-stops' error. The measured angles, not the
nominal ones, enter the Stokes fit.

## Registration

The Moon's limb is fitted in every frame to 1-2 px rms. The Sun is placed from
it using the Moon's motion: 0.602 arcsec/s from the DE440s ephemeris, toward
PA 58 +/- 9 degrees in the image, measured by minimising the four-angle null
combination. For a level camera the ephemeris gives PA 68.5, so the camera was
rolled about 10 degrees.

The zero point of the motion is mid-eclipse, 20:31:00, on a camera clock good
to +/-21 s. The Sun centres of all four sets may share an offset of up to 4.5 px
along the motion; it does not misregister the sets.

The corona is too faint to register on directly: cross-correlation locks on to
the sensor's fixed pattern. The prominence is covered progressively by the
Moon and is not used either.

## Results

| r (solar radii) | I (DN/s) | pB (DN/s) | p | U_t / I | four-angle null / I |
|---|---|---|---|---|---|
| 1.04-1.12 | 2497 | 648 | 0.260 | -0.021 | -0.016 |
| 1.20-1.28 | 824 | 299 | 0.364 | -0.008 | -0.007 |
| 1.44-1.52 | 253 | 104 | 0.409 | -0.011 | -0.009 |
| 1.60-1.68 | 145 | 59 | 0.410 | -0.011 | -0.009 |
| 2.00-2.08 | 51 | 20 | 0.387 | -0.010 | -0.010 |
| 2.32-2.40 | 28 | 10 | 0.356 | -0.006 | -0.012 |

Full profile and 45-degree sectors in `measurements/polarisation.json`.
Statistical errors on p are 0.001-0.009; the systematic from linearisation is
+/-0.02.

p is the tangential component, Q_t / I: linear in the data and free of the
positive noise bias of sqrt(Q^2 + U^2). It is the polarisation of all the
light, so a lower limit on the K-corona's own. U_t / I and the four-angle null
both sit at -0.01 throughout, the scale of a 0.7 degree angle error or a 2 per
cent throughput difference between sets 1 and 3 and sets 2 and 4.

The polarisation angle is within a few degrees of tangential everywhere except
at the prominence near PA 95, which is low in p, as emission should be.

By sector, p ranges from 0.5 at PA 45-90 to 0.2 at PA 135-180. The low sector
is also 2-3 times fainter than the ring median in I, and further below it in
pB (`polar.png`), with a sharp, roughly radial edge. e07a, with its own
unrecorded roll, shows a similar faint sector to the lower left. Part of the
sector contrast in p is the light on the Moon's disc, below; the rest is
consistent with a coronal hole or a gap between streamers, where the K-corona
is faint and unpolarised light makes up more of the total.

## Signed polarisation and the 45-degree null

`tangential.png` maps Q_t, the light polarised along the limb less the light
polarised outward from it: positive for tangential polarisation, negative for
radial; and U_t, the component at 45 degrees to the limb. As differences
rather than ratios, both go to zero where the corona is faint.

| | |
|---|---|
| bins with Q_t > 3 sigma | 87 per cent |
| bins with Q_t < -3 sigma | none |
| bins with abs(U_t) > 3 sigma | 14 per cent |

U_t around each ring, as a fraction of Q_t:

| r (solar radii) | mean | first harmonic | second harmonic |
|---|---|---|---|
| 1.04-1.15 | -0.042 | 0.155 | 0.146 |
| 1.15-1.30 | +0.009 | 0.058 | 0.071 |
| 1.30-1.60 | +0.009 | 0.054 | 0.065 |
| 1.60-2.00 | -0.001 | 0.056 | 0.043 |

A fraction f is an angle of f/2 radians: about 1.6 degrees beyond 1.15 solar
radii and 4 degrees inside it. The first harmonic has the form of a Sun-centre
error but not its radial dependence, which would fall as 1/r; the second has
the form of a throughput difference between sets of about 2 per cent. Neither
is identified. Together they set the accuracy of the polarisation angle.

## On e07a's corona

`vectors.png` draws the polarisation as bars over `export/corona-enhanced.png`:
one per 89 arcsec, along the electric vector, length proportional to p, where
Q_t exceeds 4 sigma. `polar.png` unwraps e07a, I, pB and p on position angle
and radius.

| | |
|---|---|
| centre | the Moon in the export, (3911, 2743) px; e07a's disc fit, flipped top to bottom, gives (3912, 2743) |
| scale | lunar radius: 508.12 px in e07a, 352 superpixels in e01 |
| roll | e07a PA = e01 PA + 318.0 degrees |
| roll, 1.15-1.5 / 1.5-2.0 lunar radii | 318.9 / 317.9 |
| correlation | 0.53; mirrored 0.30; best more than 30 degrees away 0.26 |

e07a's `disc-geometry.json` is in the merged FITS array's row order; the
export is the camera's, upright. The export is not mirrored relative to e01,
whose orientation is fixed by the Moon's motion agreeing with the ephemeris.
e07a was on an equatorial tracker, about 47 degrees from the horizon at the
Sun's position, and e01 about 10 degrees off level: the measured 42 degree
difference matches in size; the sign is not checked.

The e01 grid is centred on the Sun and e07a's reference is the Moon, at most
10 arcsec apart over the e07a run.

In `polar.png` the faint sector at PA 130-200 is faint in I, fainter in pB and
low in p from 1.2 solar radii out, where the light on the Moon's disc is a
small share. Beyond about 2 solar radii p is highest near PA 67 and 247 and
lowest near 157 and 337, the pattern that light adds; there the sector pattern
in p is partly instrumental.

## Light on the Moon's disc

| ρ / R_moon | 0-0.1 | 0.2-0.3 | 0.4-0.5 | 0.6-0.7 | 0.8-0.9 |
|---|---|---|---|---|---|
| I, 1/30 s (DN/s) | 58 | 62 | 69 | 72 | 68 |

Mean 69 DN/s, 2.8 per cent of the corona at 1.04-1.12 solar radii. Not
removed by the sky subtraction, which uses columns beyond 2.6 lunar radii.

| | p | angle (PA) |
|---|---|---|
| Moon's disc | 0.142 | 156.8 |
| whole corona, integrated, 1.0-2.6 R_moon | 0.107 | 163.1 |
| whole corona, integrated, 1.3-2.6 R_moon | 0.140 | 158.9 |

Q and U are constant across the disc to within about 2 DN/s, and match the
corona's own integrated polarisation. The light is therefore corona light,
redistributed over a scale large against the Moon -- scattering in the
atmosphere or the lens, or a ghost between the polariser and the lens -- not
sky.

Its distribution outside the Moon is not determined. Power-law, Gaussian and
top-hat kernels, fitted to the disc, either fail to reproduce its flatness or
put more light at 2 solar radii than is compatible with p = 0.39 there. It is
not subtracted.

Effect on the results: at fixed angle 157 degrees, its tangential projection is
+0.14 of its intensity around PA 67 and -0.14 around PA 157, and integrates to
zero around a ring. Whole-ring pB is unaffected to first order; single sectors
are not, with the largest shifts in the two sectors where p is highest and
lowest.

## Density and temperature

pB is the K-corona alone: the F-corona and the sky are unpolarised this close
to the Sun. `05_density.py` fits n(r) = sum c_k r^-k, c_k >= 0, through the
van de Hulst line-of-sight integral for a limb-darkened Sun (u = 0.63), over
1.06-2.40 solar radii. Without an absolute calibration n(r) is relative; one
scale serves every sector.

The scale-height temperature follows from the slope of ln n against 1/r for a
static, isothermal corona, T = 1.387e7 K / (d ln n / d(1/r)), mean molecular
weight 0.6.

| r (solar radii) | 1.1 | 1.3 | 1.5 | 1.7 | 1.9 |
|---|---|---|---|---|---|
| n, relative | 1.00 | 0.32 | 0.14 | 0.072 | 0.043 |
| T, whole corona (MK) | 1.76 | 1.69 | 1.66 | 1.65 | 1.63 |
| T, range over systematics (MK) | 1.71-1.81 | 1.67-1.71 | 1.64-1.68 | 1.63-1.67 | 1.61-1.69 |

The range covers three power-law bases, fit ranges ending at 1.8, 2.1 and 2.4
solar radii, u from 0.5 to 0.75, and pB scaled by +/-5 per cent toward the
faint end, the size of the linearity residual. Mean molecular weight 0.5
instead of 0.6 lowers every T by 17 per cent. Reduced chi-squared 0.35.

The temperature assumes hydrostatic equilibrium. Where the plasma flows
outward it overestimates the electrons' own temperature.

Per sector, at 1.1 solar radii, density runs from 0.46 (PA 135-180) to 2.06
(PA 45-90) of the whole-corona value, and T from 1.1 MK (PA 135-180) to
2.0 MK (PA 0-45). Near the limb the light on the Moon's disc is 3 per cent of
the corona and these values hold; beyond about 1.5 solar radii the sector
temperatures diverge (`density.png`) and are not used.

## Known issues

- **Light on the Moon's disc.** Above. Single sectors beyond about 1.5 solar
  radii are affected; whole-ring pB is not.
- **Linearity.** 1/30 s against 1/60 s deviates by up to 5 per cent at
  0.3-2.5 DN per pixel after correction.
- **Speed of the Moon.** The null combination prefers 1.2 times the ephemeris
  speed, with a broad minimum. The ephemeris value is used.
