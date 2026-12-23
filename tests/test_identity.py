"""Unpack both discs, then pack them with no edits: they come back byte for byte. Never let this go red.

The archive and LZSS half is test_archive.py. Both skip in a clone without the dumps, unless pytest gets --no-skips.
"""
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

import arc
import build
import disc

ROOT = Path(__file__).resolve().parents[1]
DUMPS = {n: ROOT / f"rom/Gate Keepers (Japan) (Disc {n}).bin" for n in (1, 2)}


@pytest.fixture
def images(need, whole):
    """Places for one image of each disc, emptied afterwards (600 MB each)."""
    need(any((ROOT / "tools/mkpsxiso").rglob("mkpsxiso*")), "no tools/mkpsxiso")
    out = {n: ROOT / f"work/identity/{os.getpid()}_{n}.bin" for n in (1, 2)}
    yield out
    for p in out.values():
        p.unlink(missing_ok=True)
        p.with_suffix(".cue").unlink(missing_ok=True)


def test_discs_rebuild_byte_identical(every_file, images):
    """The real build path, with every archive file taken out and put back in; both discs at once."""
    pins = dict(reversed(l.split(None, 1)) for l in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                if l.strip() and not l.startswith("#"))
    game = build.make(every_file)

    def rebuilt(n):
        with open(build.write(n, *game, images[n]), "rb") as f:
            return hashlib.file_digest(f, "sha1").hexdigest()

    with ThreadPoolExecutor(2) as pool:
        got = dict(zip((1, 2), pool.map(rebuilt, (1, 2))))
    for n in (1, 2):
        assert got[n] == pins[f"rom/{DUMPS[n].name}"], f"if work/disc{n} was edited by hand, delete it and run again"


def test_an_edit_reaches_the_disc_and_nothing_else_changes(whole, images):
    """Guards against packing the original tree whatever the edits are, and against files that move."""
    _, data, ents = whole
    start, count = next((s, n) for g, i, _, s, n in ents if (g, i) == (14, 1))
    text = b"MARKER " + arc.payload(data, start, count)[7:]
    build.write(1, *build.make({(14, 1): text}), images[1])
    changed, sector, step = set(), 0, 4096
    with open(DUMPS[1], "rb") as a, open(images[1], "rb") as b:
        while (x := a.read(2352 * step)) + (y := b.read(2352 * step)):
            assert len(x) == len(y)
            if x != y:
                changed |= {sector + k // 2352 for k in range(0, len(x), 2352) if x[k:k + 2352] != y[k:k + 2352]}
            sector += step
        b.seek((arc.MAIN_LBA + start) * 2352 + 24)
        assert b.read(7) == b"MARKER "
    assert changed == {arc.MAIN_LBA + start}


def test_a_file_that_changes_size_is_refused(whole):
    with pytest.raises(ValueError, match="must stay"):
        disc.pack(1, {"MAIN.TIM": whole[1] + b"\0"}, ROOT / "work/identity/never.bin")
