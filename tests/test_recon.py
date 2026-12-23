"""What docs/re/ states about the discs, proven again from the dumps (skipped in a clone without them)."""
import collections
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import arc
import cards
import lzss
import scn
import tim

DUMPS = [ROOT / f"rom/Gate Keepers (Japan) (Disc {n}).bin" for n in (1, 2)]
needs_dumps = pytest.mark.skipif(not all(p.exists() for p in DUMPS), reason="no dumps in rom/")
MOVIES = {f"MO{n:02d}" for n in (*range(0, 7), *range(14, 33))}


@pytest.fixture(scope="module")
def game():
    return arc.load()


@needs_dumps
def test_both_discs_hold_the_same_program_and_archive(game):
    other = arc.load(2)
    assert game[0][:8] == b"PS-X EXE" and game[0] == other[0] and game[1] == other[1]


@needs_dumps
def test_index_covers_the_archive_except_the_documented_gaps(game):
    _, data, ents = game
    seen = set()
    for *_, start, count in ents:
        seen.update(range(start, start + count))
    gaps = {0: 38, 2859: 1, 3896: 1, 8317: 1, 9120: 1, 9277: 1, 9532: 259, 10128: 31, 12420: 2, 15091: 1, 16092: 1, 16544: 1}
    assert len(ents) == 851
    assert set(range(len(data) // 2048)) - seen == {s + k for s, n in gaps.items() for k in range(n)}


@needs_dumps
def test_story_scripts_decode_and_every_jump_lands(game):
    _, table, files = scn.files()
    jumps = messages = 0
    for d in files.values():
        ins, end = scn.decode(d, table)
        assert ins[-1][1] == 0xFF and not d[end:].rstrip(b"\0").removeprefix(b"\xff")
        ok = {p for p, *_ in ins} | {p + 1 + len(a) for p, op, a in ins if table[op] == "str"}
        for _, op, a in ins:
            if op == 0xB1:
                messages += 1
                a.decode("cp932")
            for o in scn.targets(op, a):
                jumps += 1
                assert struct.unpack_from("<H", a, o)[0] in ok
    assert (len(files), messages, jumps) == (58, 7074, 5555)


@needs_dumps
def test_no_other_command_holds_an_address(game):
    """The 356 rows of command 80 were missed once: their numbers all land on a command. Look at every pair of bytes."""
    _, table, files = scn.files()
    uses, hits = collections.Counter(), collections.Counter()
    for d in files.values():
        ins, _ = scn.decode(d, table)
        starts = {p for p, *_ in ins}
        for _, op, a in ins:
            if op not in (0xB1, 0xB4, 0xBC):  # texts, and the branch whose layout scn.targets() reads
                known = scn.targets(op, a)
                for o in range(len(a) - 1):
                    v, = struct.unpack_from("<H", a, o)
                    if o not in known and v >= 0x100:
                        uses[op, o] += 1
                        hits[op, o] += v in starts
    suspects = {k: (hits[k], n) for k, n in uses.items() if n >= 5 and hits[k] > 0.3 * n}
    assert not suspects


@needs_dumps
def test_every_story_character_has_a_glyph(game):
    """The code table (archive 0/2) is the encoding: one code per font cell, then four blanks and FF."""
    _, data, ents = game
    s, n = next((s, n) for g, i, _, s, n in ents if (g, i) == (0, 2))
    raw = data[s * 2048:(s + n) * 2048].rstrip(b"\0").replace(b"\r\n", b"")
    cells = 21 * 23 * 4 * 2
    assert raw[cells:] == b"\x81\x40" * 4 + b"\xff"
    glyphs = {raw[i:i + 2] for i in range(0, cells, 2)}
    _, table, files = scn.files()
    codes = {b"\xb1\xb1", b"\xb2\xb2", b"\xb3\xb3"}
    missing = {}
    for f, d in files.items():
        for p, op, a in scn.decode(d, table)[0]:
            if op in (0xB1, 0xB4):
                for i in range(0, len(a), 2):
                    if a[i:i + 2] not in glyphs | codes:
                        missing.setdefault(a[i:i + 2], (f, hex(p)))
    assert missing == {b"\xb1\xc0": (28, "0xac3")}  # the game's own typo for a line break; it draws nothing


@needs_dumps
def test_every_packed_file_unpacks_to_its_declared_size(game):
    _, data, ents = game
    packed = [lzss.blocks(data[s * 2048:(s + n) * 2048], g) for g, _, _, s, n in ents if g in (23, 24, 25, 26)]
    assert len(packed) == 87 and all(packed)  # unpack() raises when the size is wrong


@needs_dumps
def test_chapter_card_layout_is_where_the_notes_say(game):
    rows = cards.rows(game[0])
    assert rows[1] == [10, 11, 12, 13, 14, 15, 13, 16, 13, 17, 18, 99]
    assert set(rows[29]) == {99} and all(n < 30 or n == 99 for r in rows for n in r)


def survey():
    lines = (ROOT / "docs/re/graphics-text.tsv").read_text(encoding="utf-8").splitlines()
    rows = [l.split("\t") for l in lines]
    assert all(len(r) == 5 and all(r) for r in rows)
    return rows[1:]


def expand(files):
    if files.startswith("MO"):
        out = set()
        for part in files.split(","):
            a, _, b = part.partition("-")
            out |= {f"MO{k:02d}" for k in range(int(a[2:]), int((b or a)[2:]) + 1)} & MOVIES
        return out
    g, _, idx = files.partition("/")
    out = set()
    for part in idx.split(","):
        a, _, b = part.partition("-")
        out |= {(int(g), k) for k in range(int(a), int(b or a) + 1)}
    return out


@needs_dumps
def test_survey_accounts_for_every_image_and_movie_once():
    seen = [f for r in survey() for f in expand(r[1])]
    images = {tuple(int(x) for x in re.match(r"(\d+)_(\d+)", name).groups()) for name, _ in tim.archive_tims()}
    assert len({r[0] for r in survey()}) == len(survey())
    assert len(seen) == len(set(seen))
    assert set(seen) == images | MOVIES


def test_notes_index_lists_every_file():
    index = (ROOT / "docs/re/README.md").read_text(encoding="utf-8")
    for p in (ROOT / "docs/re").iterdir():
        assert p.name == "README.md" or f"({p.name})" in index, p.name
