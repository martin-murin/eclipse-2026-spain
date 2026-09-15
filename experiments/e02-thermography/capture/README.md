# e02-thermography — capture

The scripts that drove the two cameras during totality, 12 August 2026. Written
by Jakub Kubina, who operated both bodies. Mode 555: they are a record of what
ran, so changes belong in a copy.

```
eos550d.sh    ISO 800, f/8,   400 mm   3 loops x 6 exposures, 1/350 -> 1/10
eos600d.sh    ISO 400, f/5.6, 145 mm   3 loops x 6 exposures, 1/10 -> 1/320
```

Both were identified from the frames rather than from memory: ladder, loop count,
ISO and aperture match `data/e02-thermography-550d/` and `-600d/` exactly.

## Requested and recorded exposures

The 550D ladder was taken from the expedition brochure and is not what the body
delivered:

| requested | 1/350 | 1/180 | 1/90 | 1/45 | 1/20 | 1/10 |
|---|---|---|---|---|---|---|
| recorded | 1/400 | 1/200 | 1/100 | 1/50 | 1/20 | 1/10 |

Each unsupported value was quantised to the nearest 1/3 stop, in every case the
shorter exposure. The 600D ladder was specified in supported values and was
recorded unchanged. Exposures for a future run should be taken from the body's own
list.

## Interval

No delay is set anywhere in either script. Each frame is one `--set-config
shutterspeed` followed by one `--capture-image`, and that round trip over USB took
4.9 s on the 550D and 5.5 s on the 600D. Three ladders is what fits in 102 s of
totality at that rate, which is the origin of the 18-frame count rather than any
chosen limit.

## Batching

Both scripts assemble all eighteen set-config and capture pairs into a single
`gphoto2` invocation. The same pattern was found to drop writes on the Sony body
of e07 and was abandoned there; on both Canon bodies every frame was recorded with
the correct exposure in sequence. The behaviour is body-dependent and is worth
testing on any new body rather than assumed.
