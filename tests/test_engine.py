"""The English text engine on the data: what the encoder writes is safe for the game's loops, fits, and is found again."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import arc  # noqa: E402
import engine  # noqa: E402
import entext  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402

FORBIDDEN = {0x00, 0x0A, 0x0D, 0x22, 0x5F, 0x7C}  # end marks, line ends and quotes: the game's loops look for them
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def letters(raw, long_texts=None):
    """What asm/text.asm draws for these bytes: (text, pixels up to the end of the last letter)."""
    pairs = dict(zip(entext.PAIR_CODES, entext.PAIRS))
    text, pen, end, i = bytearray(), 0, 0, 0
    while i < len(raw) and raw[i] not in (0, entext.PAD, ord("|"), ord("_")):  # the last two: the game's own end marks
        c = raw[i]
        i += 1
        if c in entext.LONG:
            table = long_texts.binary()
            at = struct.unpack_from("<H", table, 2 * (c - 2 << 8 | raw[i]))[0]
            return letters(table[at:table.index(b"\0", at)])
        if c == entext.SKIP:
            pen += raw[i]
            i += 1
        elif c != entext.FILL:
            for ch in entext.codes(pairs[c]) if c in pairs else bytes((c,)):
                text.append(ch)
                pen += entext.font()[ch][0]
                end = pen - 1
    return bytes(text), end


@pytest.fixture(scope="module")
def built(whole, need):
    need(engine.ARMIPS.exists(), "no tools/armips")
    return {marker: insert.edits(marker) for marker in (False, True)}


def test_every_character_and_pair_is_drawn_and_no_code_is_special():
    assert {chr(c) for c in set(range(0x20, 0x7F)) - set(entext.font())} <= set('"_|}~$<>')  # the encoder refuses them
    assert not FORBIDDEN & (set(entext.font()) | set(entext.PAIR_CODES) | set(entext.LONG) | set(entext.LONG_SECOND))
    assert len(entext.PAIRS) == len(entext.PAIR_CODES)
    assert len(entext.letters_binary()) == 12 * 0x5F


@pytest.mark.parametrize("text", ["I", "Hello.", "illicit little lilies", "WWWWMMMM", 'He said "no", then left...', "the thing in the other one"])
def test_a_line_holds_its_letters_in_whole_cells(text):
    raw = entext.line(text, insert.STORY)
    drawn, end = letters(raw)
    assert drawn == entext.codes(text) and end == entext.width(text)
    assert len(raw) % 2 == 0 and end <= len(raw) // 2 * entext.CELL and not FORBIDDEN & set(raw)


def test_a_line_that_needs_more_pairs_than_it_has_uses_letter_pairs_then_fails():
    text = "the little thing is still in there, is it"
    most = len(entext.line(text, insert.STORY)) // 2 - 2
    raw = entext.line(text, insert.STORY, most)
    assert len(raw) // 2 <= most and letters(raw)[0] == entext.codes(text)
    with pytest.raises(ValueError):
        entext.line("W" * 60, insert.STORY, 19)


def test_fields_keep_their_size_and_long_ones_are_referred_to():
    long_texts = entext.Long()
    for text, pairs, center in (("Fei", 6, False), ("Illicit lilies", 6, False), ("Laser", 10, True), ("Kick", 10, True)):
        raw = entext.field(text, pairs, center, long_texts)
        assert len(raw) == 2 * pairs and not FORBIDDEN & set(raw) and letters(raw, long_texts)[0] == entext.codes(text)
    for n in range(300):  # past the first page of the list
        raw = entext.field(f"ilil{n}il", 3, long_texts=long_texts)
        assert letters(raw, long_texts)[0] == entext.codes(f"ilil{n}il") and not FORBIDDEN & set(raw)
    with pytest.raises(ValueError):
        entext.field("W" * 12, 6)


def test_names_are_stored_given_name_first():
    raw, pairs = entext.stored_name("Shun", "Ukiya")
    assert raw[:2 * pairs].rstrip(b"\x7f") == b"Shun\x07" and raw[2 * pairs:].startswith(b"\x07Ukiya||")
    assert len(raw) == 16
    for given, family in (("Al", "Bo"), ("Abcde", "Fghij"), ("A", "B")):
        raw, pairs = entext.stored_name(given, family)
        assert len(raw) == 16 and raw.index(b"||") % 2 == 0 and pairs <= 3
    with pytest.raises(ValueError):
        entext.stored_name("Abcdef", "B")


def test_every_date_fits_the_five_cells_of_the_story():
    # asm/text.asm write_date: two pixels for each gap in March and May, else three; all scenes are in 1969 or 1970
    widest = max(entext.width(f"{m}{d},{y}") + (4 if m in ("Mar", "May") else 6)
                 for m in MONTHS for d in range(1, 32) for y in (1969, 1970))
    assert widest == 60 == insert.limit({"id": "80014A68", "kind": "date", "jp": "昭和年月日"})


def test_all_texts_fit(built):
    for marker, (program, new, problems) in built.items():
        assert problems == [], marker
        assert len(program) == len(arc.load()[0])


def test_a_line_the_box_would_drop_is_refused():
    box = insert.BOXES["message"]
    insert.lines("one[nl]two[nl]three", insert.STORY, box)
    with pytest.raises(ValueError, match="4 lines"):
        insert.lines("one[nl]two[nl]three[nl]four", insert.STORY, box)


def test_every_reference_leads_to_its_string(built):
    """Each pointer and lui/addiu pair of a program string gives the marker with that string's own id."""
    program, new, _ = built[True]
    long_texts = None
    payload = new[0, 2]
    checked = 0
    for e in insert.script()["program.json"]:
        if e["id"] in insert.ENGINE_TEXT | set(insert.FIELDS) or e["kind"] in ("default name", insert.TITLE):
            continue
        targets = [struct.unpack_from("<I", program, arc.off(int(p, 16)))[0] for p in e["ptr"]]
        for pair in e["code"]:
            hi, lo = (struct.unpack_from("<H", program, arc.off(int(x, 16)))[0] for x in pair.split(":"))
            targets.append((hi << 16) + (lo ^ 0x8000) - 0x8000)
        head = entext.codes(e["id"][3:7])
        for at in targets:
            raw = payload[at - engine.PAYLOAD_AT:][:24] if at >= engine.PAYLOAD_AT else program[arc.off(at):][:24]
            if raw[0] in entext.LONG:
                continue
            assert at == int(e["id"], 16) or at >= engine.PAYLOAD_AT, e["id"]
            if insert.cells(e) > 3:
                assert letters(raw)[0].startswith(head), (e["id"], raw)
                checked += 1
    assert checked > 150


def reads(w):
    """Registers an R3000 instruction reads."""
    op, rs, rt, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 63
    if op == 0:
        return {rt} if fn < 4 else {rs, rt}
    if op in (2, 3, 15):  # j, jal, lui
        return set()
    if op == 16:  # coprocessor 0: only the moves to it read a register
        return {rt} if rs == 4 else set()
    return {rs, rt} if op in (4, 5) or op >= 40 else {rs}


def late_loads(word, places):
    """Addresses of instructions that read a register in the instruction right after its load: the console gives them the
    old value, an emulator may not. A load in a delay slot counts for the branch's target too."""
    out = []
    for at in places:
        w = word(at)
        if not 32 <= w >> 26 <= 38 or not w >> 16 & 31:
            continue
        nexts, before = [], word(at - 4) or 0
        op = before >> 26
        if op in (2, 3):
            nexts.append(at & 0xF0000000 | (before & 0x3FFFFFF) << 2)
        elif op in (1, 4, 5, 6, 7):
            nexts.append(at + 4 * ((before & 0xFFFF ^ 0x8000) - 0x8000))
        if op not in (2, 3) and not (op == 0 and before & 63 in (8, 9)):
            nexts.append(at + 4)
        out += [f"{at:08X}" for n in nexts if word(n) is not None and (w >> 16 & 31) in reads(word(n))]
    return out


def test_no_instruction_reads_a_register_right_after_its_load(built, whole):
    lw_t0, use_t0, nop = 0x8D080000, 0x25080001, 0
    assert late_loads({0: nop, 4: lw_t0, 8: use_t0}.get, [4]) == ["00000004"]
    assert late_loads({0: 0x11200002, 4: lw_t0, 8: nop, 12: use_t0}.get, [4]) == ["00000004"]  # a branch to 12
    assert late_loads({0: nop, 4: lw_t0, 8: nop, 12: use_t0}.get, [4]) == []

    program, new, _ = built[True]
    payload, original = new[0, 2], whole[0]

    def word(at):
        d, k = (payload, at - engine.PAYLOAD_AT) if at >= engine.PAYLOAD_AT else (program, arc.off(at))
        return struct.unpack_from("<I", d, k)[0] if 0 <= k <= len(d) - 4 else None

    changed = [k for k in range(0x800, len(program), 4) if program[k:k + 4] != original[k:k + 4]]
    changed = [a for a in (0x80010000 - 0x800 + k for k in changed) if a >= 0x80018000]  # before that: strings, pointers
    calls = [0x80000000 | (word(a) & 0x3FFFFFF) << 2 for a in changed if word(a) >> 26 in (2, 3)]
    start = end = min(a for a in calls if a >= engine.PAYLOAD_AT)  # init, the first routine
    while word(end) >> 24 != 0x80:  # the table of return addresses behind the code
        end += 4
    assert end - start > 1500
    assert late_loads(word, range(start, end, 4)) == []
    assert late_loads(word, sorted({a + d for a in changed for d in (-4, 0)})) == []


def test_the_payload_fits_the_memory_it_was_measured_for(built):
    """The game's largest scene left 39,552 bytes; the engine's buffers take 17,352 of them (docs/re/font-engine.md).
    The players' build keeps 4 KB more than any scene used. The marker build only runs in our tours; its story scripts are
    as long as the boxes allow and took 2 KB more than the original's (HEAP=1), so that much must stay free there."""
    for marker, spare in (False, 4096), (True, 2048):
        assert len(built[marker][1][0, 2]) + 17352 <= 39552 - spare


def test_every_character_a_japanese_save_can_name_the_player_with_is_in_the_font(whole):
    table = engine.font_sheet()[1]
    have = {table[k:k + 2] for k in range(0, len(table), 2)}
    files = engine._files()
    rows = [ln[:10] for n in (9, 10) for ln in files[n].split(b"\r\n") if len(ln) == 12 and ln.endswith(b"||")]
    assert len(rows) > 200
    assert {ln[k:k + 2] for ln in rows for k in range(0, 10, 2)} | {c.encode("cp932") for c in engine.DEFAULT_NAME} <= have


def test_the_white_of_a_song_ends_with_its_line(built, whole):
    option = gfx.groups()["option"]
    d = built[False][1][20, 2]
    for song, lines in enumerate(option.LYRICS):
        x, width, first, last = (struct.unpack_from("<50h", d, option.PARTS + 400 * song + 100 * k) for k in range(4))
        ends = [a + b for a, b in zip(x, width) if a >= 0]
        starts = [k for k in range(len(ends)) if not k or x[k] < ends[k - 1]]  # the parts of a line touch each other
        assert len(starts) == len(lines)
        for k, after, text in zip(starts, [*starts[1:], len(ends)], lines):
            wide = gfx.pixel(text).shape[1]
            assert x[k] == (256 - wide) // 2 and ends[after - 1] >= (256 + wide) // 2
            assert all(last[n] > first[n] for n in range(k, after))
