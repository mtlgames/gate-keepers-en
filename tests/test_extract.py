"""script/ holds every text of the game: it encodes back to the original bytes, and no text range has a gap (phase 4)."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import arc  # noqa: E402
import extract  # noqa: E402
import gktext as gk  # noqa: E402
import lzss  # noqa: E402
import scn  # noqa: E402

KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x41\x42\x45\x48\x49\x5b]|[\x88-\x97][\x40-\xfc]){3,}")


@pytest.fixture(scope="module")
def dump(whole):
    return extract.dump()


@pytest.fixture(scope="module")
def table(whole):
    return scn.decoder_table(whole[0])


@pytest.fixture(scope="module")
def program(whole):
    exe, main, entries = whole
    return gk.program_strings(exe, gk.glyphs(main, entries))


def group(files, g):
    return {i: d for (a, i), d in files.items() if a == g}


def texts(dump, path):
    return {e["id"]: e["jp"] for e in dump[path]}


# ---- script/ is the game's text ----

def test_script_files_match_the_game(dump):
    assert extract.compare(dump) == [], "run tools/extract.py"


def test_ids_are_unique_and_counts_are_the_documented_ones(dump):
    kinds = {}
    ids = [e["id"] for rows in dump.values() for e in rows]
    for path, rows in dump.items():
        for e in rows:
            key = path.split("/")[0], e["kind"]
            kinds[key] = kinds.get(key, 0) + 1
    assert len(ids) == len(set(ids)) == 10071
    assert kinds["story", "message"] == 7074 and kinds["story", "choice"] == 131
    assert [kinds["battle", k] for k in ("attack", "unit", "talk", "retreat", "objective")] == [360, 356, 1336, 270, 60]
    assert len(dump["program.json"]) == 347 and len(dump["option.json"]) == 137


def test_only_known_strings_hold_raw_bytes(dump):
    """A new [XX] is a control code nobody has read yet, or data taken for text."""
    odd = {e["id"]: "".join(re.findall(r"\[[0-9A-F]{2}\]", e["jp"])) for rows in dump.values() for e in rows}
    assert {k: v for k, v in odd.items() if v} == {
        "11C0AC3": "[B1][C0]", "201000C": "[0D][0A]", "2100004": "[20][20]", "2100006": "[20][20]",
        "21B0002": "[20][20]", "21D0002": "[20][20]"}


def test_viewer_uses_the_same_ids(dump):
    import viewer
    want = [e["id"] for p, rows in dump.items() if "/" in p for e in rows if e["kind"] not in ("attack", "unit")]
    assert sorted(x for v in viewer.ids().values() for x in v) == sorted(want)


# ---- roundtrip: the files made again from the text of script/ ----

def test_story_files_roundtrip(dump, every_file, table):
    for i, d in group(every_file, 35).items():
        jp = texts(dump, f"story/story_{i + 1:02d}.json")
        codes = {p: gk.CODES[op] for p, op, *_ in gk.story_strings(d, table)}
        assert gk.story_insert(d, table, {p: gk.encode(jp[f"1{i:02X}{p:04X}"], c) for p, c in codes.items()}) == d, i


def test_battle_files_roundtrip(dump, every_file):
    for i, d in group(every_file, 14).items():
        jp = texts(dump, f"battle/battle_{i:02d}.json")
        assert gk.battle_insert(d, {x.start: gk.encode(jp[gk.battle_id(i, x)]) for x in gk.battle_strings(d)}) == d, i


def test_program_and_titles_roundtrip(dump, whole, every_file):
    exe, d = bytearray(whole[0]), every_file[20, 2]
    for e in dump["program.json"]:
        raw, o = gk.encode(e["jp"]), arc.off(int(e["id"], 16))
        assert exe[o:o + len(raw)] == raw, e["id"]
    new = {int(k[5:], 16): gk.encode(v) for k, v in texts(dump, "option.json").items()}
    assert new.keys() == gk.option_strings(d).keys() and gk.option_insert(d, new) == d


# ---- insertion with other lengths ----

@pytest.mark.parametrize("grow", [1, 7, 40])
def test_story_jumps_follow_texts_that_grow(every_file, table, grow):
    for i, d in group(every_file, 35).items():
        if len(d) > 25000 and grow == 40:
            continue  # would pass 64 KB, which story_insert refuses
        old = scn.decode(d, table)[0]
        new = scn.decode(gk.story_insert(d, table, {p: a + b"\x81\x40" * grow for p, op, a in old if op in gk.CODES}),
                         table)[0]
        real = [x for x in new if x[1] != 0 or len(new) == len(old)]
        assert [op for _, op, _ in real] == [op for _, op, _ in old], i
        place = {p: k for k, (p, *_) in enumerate(real)}
        for k, (p, op, a) in enumerate(old):
            for o in scn.targets(op, a):
                was, = struct.unpack_from("<H", a, o)
                now, = struct.unpack_from("<H", real[k][2], o)
                before = [n for n, (q, *_) in enumerate(old) if q == was]
                assert not before or place[now] == before[0], (i, hex(p))


def test_the_stalling_branch_of_file_3_never_meets_a_known_token(every_file, table):
    """docs/re/script.md, Traps: the low byte of the first address behind 0x192 must stay a byte the parser skips."""
    d, padded = every_file[35, 3], 0
    old = scn.decode(d, table)[0]
    k = next(k for k, (p, *_) in enumerate(old) if p == 0x192)
    target, = struct.unpack_from("<H", old[k][2], scn.targets(0xBC, old[k][2])[0])
    text = max(p for p, op, _ in old if op == 0xB1 and p < target)
    raw = next(a for p, _, a in old if p == text)
    for grow in range(128):  # every low byte of that parity once
        new = gk.story_insert(d, table, {text: raw + b"\x81\x40" * grow})
        ins = scn.decode(new, table)[0]
        nth = sum(op == 0xBC for _, op, _ in old[:k])
        args = [a for _, op, a in ins if op == 0xBC][nth]
        assert scn.targets(0xBC, args) == scn.targets(0xBC, old[k][2]), grow
        padded += len(new) > len(d) + 2 * grow
    assert padded > 0


def test_battle_numbers_survive_texts_of_another_length(every_file):
    for i, d in group(every_file, 14).items():
        old = gk.battle_strings(d)
        new = gk.battle_insert(d, {x.start: x.raw + b"\x81\x40" * (x.n % 5) for x in old})
        assert [(x.kind, x.n, x.speaker) for x in gk.battle_strings(new)] == [(x.kind, x.n, x.speaker) for x in old], i
        assert re.sub(rb'"[^"]*"', b"", new) == re.sub(rb'"[^"]*"', b"", d)


def test_codec_refuses_what_the_game_cannot_read():
    assert gk.encode("あ[nl][family][w1][0D][0A]") == "あ__$$w1\r\n".encode("cp932")
    for bad in ("abc", "[name]", "["):
        with pytest.raises(ValueError):
            gk.encode(bad)


# ---- coverage of the original ----

def test_every_end_mark_in_the_program_closes_a_known_string(whole, program):
    """Found from the other end: a || behind a glyph must be the end of a string we have."""
    exe, main, entries = whole
    known, ends = gk.glyphs(main, entries), {a + len(raw) for a, raw in program.items()}
    for lo, hi in gk.RANGES:
        for m in re.finditer(rb"\|\|", exe[arc.off(lo):arc.off(hi)]):
            a = lo + m.start()
            if exe[arc.off(a) - 2:arc.off(a)] in known:
                assert a in ends, hex(a)


def test_no_text_outside_the_known_strings_and_files(whole, every_file, program):
    """Any run of three or more kana or kanji, at any byte offset, with three different kana in it."""
    def runs(d):
        for m in KANA.finditer(d):
            t = m[0].decode("cp932", "replace")
            if len(set(re.findall("[ぁ-ヶ]", t))) >= 3:
                yield m.start(), m.end()

    exe, main, entries = whole
    covered = set()
    for a, raw in program.items():
        covered.update(range(arc.off(a), arc.off(a) + len(raw)))
    found = [a - arc.HEAD + arc.BASE for a, b in runs(exe) if not covered.issuperset(range(a, b))]
    assert [hex(a) for a in found] == ["0x800cc7a5", "0x800cc7bb", "0x800ccdb5", "0x800ccdcb"]  # a table of numbers
    hits = set()
    for (g, i), d in every_file.items():
        parts = [d] + [u for _, u in lzss.blocks(d, g)]
        if g not in (14, 35) and any(next(runs(x), None) for x in parts):
            hits.add((g, i))
    text = {(0, 2), (0, 9), (20, 2)}                  # character table, name entry (0/10 is all kanji), titles
    notes = {(0, 7), (0, 20)}                         # the developers' notes in number tables, never kept (text.md)
    pixels = {(10, 5), (10, 7), (10, 13), (10, 15), (10, 39), (10, 45), (10, 51), (24, 20), (32, 20)}
    assert hits == text | notes | pixels


def test_every_program_string_is_used(dump):
    """Cells and file numbers are reached from the start of their record; everything else has a pointer or code."""
    loose = [e["id"] for e in dump["program.json"] if not e["ptr"] and not e["code"] and e["kind"] != "technique"]
    assert loose == [f"{gk.FILE_NUMBERS + k * gk.FILE_STEP:08X}" for k in range(gk.FILE_COUNT)]


def test_name_entry_files_are_character_grids(every_file):
    """Rows of five characters: the English layout replaces them, so they are not in script/ (docs/re/text.md)."""
    for i, count in ((9, 70), (10, 1000)):
        rows = [r for r in every_file[0, i].split(b"\r\n") if r]
        assert len(rows) == count and all(len(r) == 12 and r.endswith(b"||") for r in rows)
