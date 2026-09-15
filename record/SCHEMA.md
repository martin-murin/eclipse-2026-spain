# record/ — findings and decisions

## Layout

```
verify.py        the entry point — run this
claims.json      the registry: every number, with what derives it
extract/         modules that PRODUCE claims   (each exposes claims())
checks/          modules that VALIDATE things  (each runnable standalone)
findings/        what turned out to be true
decisions/       what was chosen, and why
```

`verify.py` runs everything in `extract/`, compares the result against
`claims.json`, regenerates `analysis/constants.py`, then runs the manifest
check against every `data/*/MANIFEST.csv` — the only check there is so far. The
two module directories are split by direction, not by subject: `extract/` turns
evidence into numbers, `checks/` turns files into pass or fail. A module in
`checks/` also runs on its own — `python3 record/checks/manifest.py data/x` —
because a failing check is something to investigate, and investigating it
should not require running the whole registry.

---

Two kinds of entry, one file each, numbered in rough chronological order so the
directory reads as the history of the expedition: preparation, then capture,
then analysis.

Both are **terse by rule**. A finding is a claim plus its evidence; a decision
is a choice plus its reason. Long-form explanation belongs in `method/`, and an
entry may point at it. If an entry does not fit on one screen it is either two
entries or a method document with a finding attached.

## claims.json — every number, and what derives it

Not written by hand. `verify.py` runs every module in `extract/`, merges what
they emit, and regenerates the file; a hand edit fails the next run. There is no
template here because nobody types one.

```json
"disc.r_px": { "value": 508.12, "source": "record/extract/geometry.py" }
```

`source` names the extractor, not the evidence. To find what a number rests on,
read that module — it says where it looks.

**Authority is always upstream.** The registry is a projection, never an
original. A number arrives one of three ways, and the difference matters when
deciding how much to trust it:

- **measured** — code read data. `disc.r_px` is a circle fitted to the merge;
  rerun the fit and the number comes back. Most of the registry.
- **defined** — a document chose it, and `extract/decisions.py` projects the
  `sets:` block. `stack.rejection` is D03's, `site.lat_deg` is D10's. If the code
  and the value disagree, the code has drifted.
- **attested** — a human recorded an observation with nothing to check it
  against. Re-derivation proves only that the typing has not changed.

That distinction is not stored. It can be recovered by reading the extractor,
which is where a reader should go before quoting a number in anything that
matters.

**Two consequences worth stating.** A claim cannot rule anything out — that is
what findings are for. And a value that appears in a finding, a README or a
script should be the claim, not a copy of it: a number copied into prose is a
number that goes stale, and the registry exists so that each one has a single
home.

## findings/ — what turned out to be true

```markdown
---
id: F03
date: 2026-08-10
phase: preparation | capture | analysis
status: settled | open | superseded
---
# F03 — one-line claim, stated as a fact

**Measured.** the numbers, or the observation. What was done to establish it.

**Consequence.** what follows for the work.

**Rules out.** what this makes unnecessary or wrong. Optional but valuable —
a finding that closes doors is worth more than one that opens them.

*verified_by:* the script, log, or data that anyone could re-run
```

## decisions/ — what was chosen, and why

```markdown
---
id: D02
date: 2026-08-10
phase: preparation | capture | analysis
status: adopted | superseded
basis: verified | attested | default
attested_by: Martin          # required when basis is attested
revisit: what would settle it # required when basis is default
depends_on: [F02]
experiment: e07a-corona-hdr | all
sets:                        # optional: constants this decision defines
  stack.rejection: "rej 3 3"
---
# D02 — the choice, in the imperative

**Context.** one or two sentences: what forced a choice.

**Decision.** what was chosen.

**Because.** the reason. Cite a finding where one exists — `see F03`.

**Rejected.** the alternatives, each with one clause saying why not.

**Consequences.** what this commits the work to, including the costs accepted.

*supersedes:* / *superseded_by:*
```

## Conventions

`id` is stable and never reused; a wrong entry is marked `superseded`, not
deleted, and the replacement says what it supersedes.

`status: open` on a finding means the claim is stated but the evidence is not
in yet. The entry must name what would produce it — normally a probe under
`method/cameras/<body>/probes/`. An open finding may cite a claim that does not
exist; that is what it is waiting for. Once the probe runs and the claim
appears, `verify.py` fails until the finding is settled, so evidence cannot
arrive and go unnoticed.

`attested_by` on a finding marks one that cannot be measured — where the only
witness is a person looking at the equipment. Use it sparingly and never as a
substitute for a probe that could be written. An attested finding is weaker
than a verified one and should read that way.

## Probes

The pattern for facts about hardware:

```
probe (needs the camera) -> log (committed) -> extract/ -> claim -> verify (no camera)
```

A probe writes a log under `probes/logs/` with a `= RESULT =` block of
`key = value` lines; `record/extract/camera.py` reads the newest log per probe.
Verification therefore runs anywhere, with nothing plugged in, while the
measurement stays repeatable — re-run the probe and a number that has changed
will fail verification instead of quietly ageing.

This is stronger than the eclipse logs, which can only ever be re-read. It is
the reason a fact worth keeping gets a probe rather than a paragraph.

`phase` sorts the history: preparation (before the eclipse), capture (the day),
analysis (afterwards).

`basis` says what the decision rests on, and each value carries an obligation:

- **verified** — follows from a claim that re-derives. The claim is the receipt.
- **attested** — a human judgement that leaves no artefact. `attested_by` names
  who made it, because that is the only thing standing behind it.
- **default** — adopted from a tool without being examined. `revisit` names the
  measurement that would settle it. The field is mandatory so that `default`
  stays a marker for unfinished work rather than a place to file anything
  awkward.

`sets` makes a decision the definition of a constant. Keys become claims, and
`record/verify.py` generates them into `analysis/constants.py`, so the value
exists once and the code that uses it points back at the reasoning. Use it only
for values a decision genuinely fixes; anything measurable belongs in a finding
and anything computable belongs in `extract/`.

A finding states what is true. A decision states what was done about it. When
tempted to write both in one file, write two.
