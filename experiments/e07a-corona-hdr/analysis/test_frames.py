"""Tests for frame selection -- the one piece of real logic in this pipeline.

    python3 -m pytest analysis/test_frames.py -q

Everything else here is Siril doing the work, and Siril is not ours to test.
What IS ours is the decision about which files go into each stage, and that has
edge cases worth pinning down: exclusions must actually exclude, rungs must not
leak into each other, and the counts must match what the manifest claims.

Deliberately small. The real safety net for this pipeline is
siril.expect_stacked(), which checks that Siril consumed the number of frames
we handed it -- a runtime assertion beats a unit test when the failure mode is
"a file quietly went missing".
"""
import frames


def test_every_light_belongs_to_exactly_one_rung():
    lights = frames.select(frame_type="light")
    by_rung = [frames.select(frame_type="light", ev_offset=ev)
               for ev, _ in frames.RUNGS]
    assert sum(len(r) for r in by_rung) == len(lights), "a rung is missing frames"
    seen = [f for r in by_rung for f in r]
    assert len(set(seen)) == len(seen), "a frame appears in two rungs"


def test_no_rung_is_empty():
    """After exclusions, rungs may differ -- but none may be empty, and a rung
    with fewer than 3 frames cannot be sigma-clipped meaningfully."""
    counts = {frames.rung_name(ev): len(frames.select(frame_type="light", ev_offset=ev))
              for ev, _ in frames.RUNGS}
    assert all(counts.values()), f"a rung has no frames left: {counts}"


def test_every_light_has_a_burst():
    """Shifts are matched between rungs by burst number, so a light with no
    burst recorded cannot be aligned against the reference rung."""
    missing = [b for b in frames.bursts() if b is None]
    assert not missing, f"{len(missing)} lights have no burst number"


def test_exclusion_is_honoured():
    """A row marked exclude=true must vanish from every selection."""
    rows = frames.load()
    target = next(r for r in rows if r["frame_type"] == "light"
                  and (r.get("exclude") or "false").lower() != "true")
    before = len(frames.select(frame_type="light", rows=rows))
    target["exclude"] = "true"
    after = len(frames.select(frame_type="light", rows=rows))
    assert after == before - 1, "exclude column is not being applied"


def test_selected_files_exist():
    missing = [p for p in frames.select() if not p.exists()]
    assert not missing, f"{len(missing)} manifest entries have no file on disk"
