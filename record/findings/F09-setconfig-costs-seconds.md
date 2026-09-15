---
id: F09
date: 2026-08-22
phase: preparation
status: settled
---
# F09 — A setting change costs ~2.4 s, almost all of it a 200 ms poll loop in the driver

**Measured.** `probes/setconfig-timing.sh`, 2026-08-22, gphoto2 2.5.28, three
repeats each, values hardcoded to what the rig uses:

| change | median |
|---|---|
| `shutterspeed` 1/60 ↔ 1/500 | **2.433 s** |
| `f-number` f/8 ↔ f/11 | **2.413 s** |
| `iso` 400 ↔ 800 | **2.424 s** |
| `imagequality` Standard ↔ Fine (comparison) | 0.604 s |
| shutter + iso, one invocation | 4.970 s |
| shutter + f-number + iso, one invocation | 7.375 s |

The three exposure properties are **indistinguishable — 0.8% apart end to end**,
which is the first clue. None of the three moves anything: the iris stays open
until the exposure itself, so setting an aperture is a register write exactly
like setting a shutter speed. Three register writes costing an identical 2.4 s
says the time is not going into the write.

**It is not the camera.** A `--debug` trace of one change accounts for the time
completely: 2.43 s total, of which **eleven sleeps of exactly 0.200 s make up
2.20 s** and everything else takes 0.22 s. libgphoto2's Sony driver writes the
property and then re-reads the whole device property table every 200 ms until
the new value appears — 990 property reads across 11 polls. Both physical work
and USB latency are invisible inside that grid, which is why every property
lands on the same number.

Three controls place the floor. Bare `--auto-detect` is 0.07 s, `--get-config`
is 0.15 s, and setting a property to the value it *already holds* is 0.14 s —
no polls, because the loop exits on the first read. So there is no startup or
enumeration cost worth naming; the entire 2.4 s is the wait for the camera to
report the change back.

**They add.** Two properties in one invocation cost 4.970 s against a sum of
4.857 (ratio 1.02); three cost 7.375 against 7.270 (ratio 1.01). Batching
`--set-config` flags into a single call saves nothing. Per-invocation overhead
is negligible next to a per-property cost of ~2.42 s, so the cost of changing
the camera is simply the number of things changed.

`imagequality` is four times cheaper — roughly three polls rather than eleven.
It is not a transport baseline; it is a property that confirms sooner.

**Consequence.** Driving the ladder from the host is not affordable. Five rungs
is five shutter changes at 2.43 s = **12.2 s per ladder**, against a totality of
102 s — eight ladders at best, before a single frame is captured or downloaded.
The in-camera bracket (D02) costs nothing per rung and delivered 12 bursts in
the 68 s actually used. That decision was not an optimisation; it was the only
thing that fits.

**This is worse than planning assumed.** The figure carried through preparation
was ~1.6 s, variable across 0.9–2.2 s. The real cost is **2.42 s and steady** —
52% higher, and with no variance to exploit. D02 is better justified by the
measurement than it was by the estimate.

**Rules out.** Any capture design that sets exposure per frame over the cable
*through this toolchain*. Any hope that grouping the changes into one call
recovers the time.

**What it does not rule out**, and should not be read as: that the camera is
slow. It is not. The 2.4 s is the cost of *confirming* a change through
libgphoto2's Sony driver, not of making one.

F11 settles what that leaves open. The camera does apply the setting before it
reports it — a frame captured immediately after a change carries the new
exposure, every time. Attaching the change to a capture costs 1.52 s rather
than 2.42 s, so part of the poll is absorbed, but only part. The distinction
between "USB is too slow" and "the driver is" turns out not to matter in
practice: even with the setting taking effect instantly, the arithmetic still
rules the approach out.

*verified_by:*
`method/cameras/sony-a7r3/probes/logs/setconfig-timing-20260822-184805.log`,
`method/cameras/sony-a7r3/probes/logs/setconfig-trace-20260822-185500.log`
