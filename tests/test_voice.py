"""The subtitles of what is only spoken, and the checks that stop a line, a picture or a movie from being forgotten."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import arc  # noqa: E402
import batches  # noqa: E402
import gfx  # noqa: E402
import subs  # noqa: E402


def unpacked():
    if not (ROOT / "work/disc1/tree/XA.XA").exists():
        pytest.skip("discs not unpacked")


def test_every_movie_and_silent_clip_is_listed_and_every_line_is_english():
    unpacked()
    assert subs.incomplete(subs.load()) == []


def test_a_forgotten_source_line_or_overlap_is_reported():
    unpacked()
    doc = subs.load()
    lost = {**doc, "sources": {k: v for k, v in doc["sources"].items() if k != "MO16"}}
    assert "MO16: not listed" in subs.incomplete(lost)
    first, second = doc["entries"][:2]
    late = {**doc, "entries": [{**first, "end": second["start"] + 1}, *doc["entries"][1:]]}
    assert f"{second['id']}: starts before {first['id']} ends" in subs.incomplete(late)
    blank = {**doc, "entries": [{**first, "en": ""}, *doc["entries"][1:]]}
    assert f"{first['id']}: no English" in subs.incomplete(blank)


def test_a_line_over_a_title_of_the_movie_is_reported():
    entries = subs.load()["entries"]
    assert subs.covered(entries) == []
    early = [{**e, "start": 134.44} if e["id"] == "MO01-14" else e for e in entries]
    assert subs.covered(early) == ["MO01-14: frames 2017-2022 have 'What the...?' in the same rows"]


def test_wrap_balances_two_lines_and_refuses_more():
    text = "Remember how they buried that time capsule when the Expo closed?"
    for how in subs.MOVIE, subs.ENDING:
        assert " ".join(subs.wrap(text, how)) == text and len(subs.wrap(text, how)) == 2
        with pytest.raises(ValueError):
            subs.wrap(text * 3, how)


def test_a_subtitle_file_gives_every_line_back_with_its_picture_and_time():
    entries = [e for e in subs.load()["entries"] if e["source"] == "MO00"]
    back = subs.unpack(subs.pack("MO00", entries))
    assert len(back) == len(entries) > 1
    for (first, last, pic), (after, *_) in zip(back, [*back[1:], (1 << 16, 0, 0)]):
        assert first <= last < after
    for (_, _, pic), e in zip(back, entries):
        assert pic.any() and np.array_equal(pic, subs.picture(e["en"], subs.MOVIE))


def test_an_archive_without_a_line_or_without_the_index_is_reported(whole):
    exe, data, _ = whole
    assert subs.not_built(data) == ["the index of the subtitle files is not in the build"]
    ours = subs.files()
    _, built = arc.pack(exe, data, {(arc.EXTRA, k): d for k, d in ours.items()})
    index = arc.extra_index(ours, len(subs.ORDER))
    assert subs.not_built(built + index) == []
    k = min(ours)
    at = (arc.lba(index[4 * k:4 * k + 3]) - arc.MAIN_LBA) * 2048
    broken = bytearray(built + index)
    broken[at + len(ours[k]) // 2] ^= 0x55
    assert len(subs.not_built(bytes(broken))) == 1
    late = bytearray(built + index)
    late[at + 10] ^= 1  # the frame in which the first line leaves the screen
    assert len(subs.not_built(bytes(late))) == 1


def test_the_original_movie_counts_as_not_built(monkeypatch):
    """A build that leaves a movie alone fails; one that changes the pictures of the line passes."""
    unpacked()
    data = (ROOT / "work/disc1/tree/MO02.STR").read_bytes()
    sectors = [data[i:i + 2336] for i in range(0, len(data), 2336)]
    monkeypatch.setattr(subs.Path, "exists", lambda p: "disc2" not in p.as_posix())
    span = range(130, 150)
    monkeypatch.setattr(subs, "stream", lambda image, name: sectors)
    assert subs.untouched("MO02", {"line": span}) == ["line: disc 1 shows 20 of its 20 frames without it"]
    drawn = [s[:2000] + b"\xAA" * 8 + s[2008:] if s[8:10] == b"\x60\x01" else s for s in sectors]
    monkeypatch.setattr(subs, "stream", lambda image, name: drawn)
    assert subs.untouched("MO02", {"line": span}) == []


def test_spoken_lines_stand_in_their_chapter():
    chapters = {name: [e["id"] for e in entries] for name, entries in batches.story(ROOT / "docs/synopsis.md")}
    last = next(ids for name, ids in chapters.items() if name.startswith("29 "))
    assert last.index("11C0AC3") < last.index("A9-176-01") < last.index("A9-17D-01")
    assert {e["id"] for e in subs.load()["entries"]} <= {i for ids in chapters.values() for i in ids}


def test_a_surveyed_picture_that_nobody_drew_is_reported():
    row = {"id": "tags", "kind": "tag", "files": "31/0-2,5"}
    same, new = np.zeros((2, 2)), np.ones((2, 2))
    pic = type("Pic", (), {})
    drawn, opened = pic(), pic()
    drawn.jp, drawn.px, opened.jp, opened.px = same, new, same, same
    pics = {(31, 0, 0): drawn, (31, 1, 0): opened}
    assert gfx.files_of(row) == {(31, 0), (31, 1), (31, 2), (31, 5)}
    bad = gfx.untouched(pics, [row], set(), {(31, 2): "why"})
    assert [x.split()[1] for x in bad] == ["31/1", "31/5"]
    assert gfx.untouched(pics, [row], {"tags"}, {(31, 0): "why"}) == ["31/0: in KEPT_FILES but redrawn"]
