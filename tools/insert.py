"""Put the English of script/ into the game's files. build.py calls edits(); boxes and limits: BOXES below.

edits(marker=False) -> (program, {(group, index): payload}, problems)
    marker=True: every text becomes its id and filler letters over the full width of its box, to see where it is shown.
    A text without English stays Japanese, except that kanji not needed for names have no glyph any more.
In script/ a `|` in the English separates the fields of a text that is cut into fixed cells (FIELDS).
"""
import functools
import json
import re
import struct
import zlib
from collections import namedtuple
from pathlib import Path

import arc
import engine
import entext
import gfx
import gktext as gk
import scn
import subs

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "script"

# How a group of texts is written. pairs = pairs of bytes a line may have (one cell of 12 pixels each), lines = lines the
# box shows, fixed = the text keeps the size of the Japanese (the game reads that many cells), most = bytes in all.
Box = namedtuple("Box", "pairs lines fixed most", defaults=(None,))
BOXES = {
    # story mode: the box wraps after 20 cells by itself, so a line with a break behind it has 19
    "message": Box(19, 3, False, 319), "choice": Box(19, 3, False, 319),
    # battle scripts: the loader copies a fixed number of bytes
    "talk": Box(20, 3, False, 122), "retreat": Box(20, 3, False, 122), "objective": Box(20, 3, False, 122),
    "attack": Box(10, 1, True), "unit": Box(6, 1, True),
}
# Status page: its labels, in cells; below 0 = cells that the program fills (birthday, gate, walks or floats).
# In the English: squad | behind the age | battle points | move points | move type | weapon
# Sortie prompts: three rows of eight cells, no code for a new line.
FIELDS = {"80013438": (10, -6, 1, -11, 6, 6, 7, -2, 2), "80013C34": (8, 8, 8), "80013C68": (8, 8, 8)}
TITLE, TITLE_START, TITLE_MOST = "save title", 9, 32  # memory card titles: characters of the first part, of the whole
# Not inserted as they are: the date of a story scene (asm/text.asm writes it as "Apr 21, 1969") and the default name,
# which is made of the two names of the name screen.
ENGINE_TEXT = {"80014A68", "80012498"}
# The prompt 80013C34 when only one member can go: the game drew a 1 over its 2, asm/text.asm takes this text instead.
ONE_PROMPT = "Use left and right|to choose one|member to sortie."
SURNAME, GIVEN_NAME = "80015B04", "80015B14"
# Program strings that may grow: Room(cells of the window, lines, fixed = the game always reads that many cells).
# One that needs more than the place of the Japanese stands in the engine's payload, and its pointer is changed.
Room = namedtuple("Room", "cells lines fixed", defaults=(1, False))
ROOM = {
    "80013A88": Room(9),  # turn banner, as wide as the other one: spaces centre the text
    "gate": Room(11, fixed=True),"800CD574": Room(4, fixed=True), "800CD578": Room(4, fixed=True),  # gate, rank
    "unit name": Room(6), "speaker": Room(6), "command": Room(6), "talk name": Room(6), "weapon": Room(7, 2),
    "technique help": Room(10, 4), "command help": Room(10, 4),
}
ALWAYS_MOVED = {"gate"}  # asm/text.asm uses the old place of one
PROSE = {"technique help", "command help"}  # lines are broken here, as in the boxes of story and battle
FILLER = "The quick brown fox jumps over the lazy dog. Pack my box with five dozen liquor jugs. "
# A slip of the original: story 22 goes from Jan 13, 1970 back to Feb 5, 1969 (A4 2C 02 05: Showa 44); it is the same day as
# Feb 5, 1970 in stories 23 and 24. First digits of the ids, place in the file, bytes, right bytes.
DATE_SLIP = "115", 0x623,b"\xA4\x2C\x02\x05", b"\xA4\x2D\x02\x05"
NARRATION = "11C0AC3" # an ending's text on the whole screen. In a box the game drops line 4 (1102CA8 has one)
NARRATION_LINES = 13  # the game drops line 14 (the original ends line 13 with a line break, which looks like one more)
TORTURE = "1040022"  # the message of the marker build that shows the whole font: scene story_05 opens with it
STORY, CHOICE = ({name: pair for pair, name in t.items()} for t in (gk.STORY, gk.CHOICE))
STORY["given"], STORY["family"] = b"\xb2\xb2", b"\xb3\xb3"  # the given name stands first now (asm/text.asm)
PLAIN = {name: pair for pair, name in gk.PLAIN.items()}
GRID = ["ABCDE", "KLMNO", "UVWXY", "12345", "-'.! ", "FGHIJ", "PQRST", "Z    ", "67890", "     "]  # left half, right half


@functools.cache
def _exe():
    return arc.load()[0]


def problem(e, text):
    """Why the build would refuse this English for this entry, or None (tools/batches.py check asks)."""
    try:
        kind = e["kind"]
        if kind == TITLE:
            put_title(bytearray(_exe()), e, text, Moved())
        elif kind == "choice":
            for x in text.split("[opt]"):
                entext.line(x, STORY, BOXES[kind].pairs)
        elif kind in BOXES:
            box = BOXES[kind]
            if box.fixed:
                entext.field(text, box.pairs, kind == "attack", entext.Long())
            else:
                lines(text, STORY if kind == "message" else PLAIN, box._replace(lines=NARRATION_LINES) if e["id"] == NARRATION else box)
        elif len(e["id"]) == 9:  # option mode
            entext.field(text, len(gk.encode(e["jp"])) // 2, long_texts=entext.Long())
        elif e["id"] in (SURNAME, GIVEN_NAME):
            single(text, 5)
        elif e["id"] not in ENGINE_TEXT:
            put_program_text(bytearray(_exe()), e, text, entext.Long(), Moved())
    except ValueError as x:
        return str(x).split(": " + repr(text))[0]
    return None


def script():
    """{path below script/: [entry]}"""
    return {p.relative_to(SCRIPT).as_posix(): json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCRIPT.rglob("*.json"))}


def filler(head, cells, salt=""):
    """`head` and words up to the full width of `cells` cells, as far as single letters fill it.

    Every text starts at another word: with the same words everywhere the cells repeat, and the engine never has to
    replace any (docs/re/font-engine.md, the date box).
    """
    words = FILLER.split()
    first = zlib.crc32((head + salt).encode()) % len(words)
    text = head + " "
    for ch in " ".join((words[first:] + words[:first]) * 3):
        if entext.width(text + ch) > cells * entext.CELL or len(text) >= 2 * cells - 1:
            break
        text += ch
    while text and text.endswith(" "):
        text = text[:-1]
    return text


def torture(cells):
    """Every letter and sign of the font, with double spaces, in lines of `cells` cells."""
    signs = {code: name for name, code in entext.SPECIAL.items() if len(name) > 1 and name != "<sp>"}
    symbols = {name: ch for ch, name in entext.SYMBOLS.items()}
    order = "ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqrstuvwxyz  0123456789  "
    rest = [symbols[signs[c]] if c in signs else '"' if c == entext.SPECIAL['"'] else chr(c)
            for c in sorted(entext.font()) if chr(c) not in order]
    out = [""]
    for ch in order + "".join(rest):
        if entext.width(out[-1] + ch) > cells * entext.CELL or len(out[-1]) == 2 * cells:
            out.append("")
        out[-1] += ch
    return "[nl]".join(out)


def marker(e):
    """The English of the marker build for one entry of a story or battle."""
    jp, id_, box = e["jp"], e["id"], BOXES[e["kind"]]
    if id_ == TORTURE:
        return torture(box.pairs)
    if box.fixed:  # two letters less than fit: the code that centres an attack name takes two bytes
        return filler(id_, box.pairs)[:2 * box.pairs - 3]
    if e["kind"] == "choice":
        return "[opt]".join(filler(f"{id_}-{k + 1}", box.pairs - 2) for k in range(len(jp.split("[opt]"))))
    lines = NARRATION_LINES if id_ == NARRATION else min(len(jp.split("[nl]")), box.lines)
    width = 5 if lines > 4 else min(18, box.pairs)  # three full lines of a battle would pass its 122 bytes
    out = [filler(id_, box.pairs)] + [filler(f"line {k + 2}", width, id_) for k in range(lines - 1)]
    return "[nl]".join(out)


def wrapped(text, cells):
    """The lines a box of `cells` cells shows: script/ holds sentences, [nl] only where a line must end."""
    return [y for x in text.split("[nl]") for y in entext.wrap(x, cells)]


def lines(text, table, box):
    """A text of free length: its lines joined with the game's own break."""
    parts = wrapped(text, box.pairs)
    if len(parts) > box.lines:
        raise ValueError(f"{len(parts)} lines, the box shows {box.lines} and drops the rest: {text!r}")
    names = len(re.findall(r"\[(?:family|given)\]", text)) * (entext.NAME_BYTES - 2)
    for tight in (False, True):
        out = table["nl"].join(entext.line(x, table, box.pairs, tight) for x in parts)
        if len(out) + names <= box.most:
            return out
    raise ValueError(f"{len(out) + names} bytes with the names, the game keeps {box.most}: {text!r}")


def story(d, table, rows, texts):
    if rows[0]["id"][:3] == DATE_SLIP[0]:
        at, old, right = DATE_SLIP[1:]
        if d[at:at + 4] != old:
            raise ValueError(f"{rows[0]['id'][:3]}: no date at {at:#x}")
        d = d[:at] + right + d[at + 4:]
    new = {}
    for e in rows:
        if e["id"] not in texts:
            continue
        text, box = texts[e["id"]], BOXES[e["kind"]]
        if e["kind"] == "choice":
            raw = CHOICE["opt"].join(entext.line(x, STORY, box.pairs) for x in text.split("[opt]"))
        else:
            raw = lines(text, STORY, box._replace(lines=NARRATION_LINES) if e["id"] == NARRATION else box)
        if e["id"] == NARRATION:
            raw += b"\xB1\xB1"  # as in the original: the mark for "press a button" (here a cell of the font, 児) falls on line 14
        new[int(e["id"][3:], 16)] = raw
    return gk.story_insert(d, table, new) if new else d


def battle(n, d, rows, texts, long_texts):
    at = {gk.battle_id(n, x): x for x in gk.battle_strings(d)}
    new = {}
    for e in rows:
        if e["id"] in texts:
            box = BOXES[e["kind"]]
            text = texts[e["id"]]
            new[at[e["id"]].start] = (entext.field(text, box.pairs, e["kind"] == "attack", long_texts) if box.fixed
                                      else lines(text, PLAIN, box))
    return gk.battle_insert(d, new) if new else d


def single(text, pairs):
    """Text of the name screen: one letter a pair, full-width spaces behind it."""
    if len(text) > pairs:
        raise ValueError(f"{text!r} has more than {pairs} letters")
    raw = b"".join(b"\x81\x40" if ch == " " else entext.codes(ch) + bytes((entext.FILL,)) for ch in text)
    return raw + b"\x81\x40" * (pairs - len(text))


def name_grid(d):
    """The letters to pick from (0/9 kana, 0/10 kanji): in every page A-Z, in every second one a-z."""
    out, row = [], 0
    for ln in d.split(b"\r\n"):
        if len(ln) == 12:
            text = GRID[row % 10]
            out.append(single(text.lower() if row // 10 % 2 else text, 5) + b"||")
            row += 1
        else:
            out.append(ln)
    return b"\r\n".join(out)


class Moved:
    """Program strings at a new address, in a block at the start of the payload."""

    def __init__(self):
        self.block = bytearray()

    def add(self, program, e, raw):
        """Append `raw` and the old string's end mark; point every reference of entry `e` to it."""
        old = int(e["id"], 16)
        new = engine.PAYLOAD_AT + len(self.block)
        end = arc.off(old) + len(gk.encode(e["jp"]))
        self.block += raw + bytes(program[end:end + 2]) + b"||"
        if not e["ptr"] and not e["code"]:
            raise ValueError(f"{e['id']}: no reference to change")
        for p in e["ptr"]:
            struct.pack_into("<I", program, arc.off(int(p, 16)), new)
        for pair in e["code"]:
            hi, lo = (arc.off(int(x, 16)) for x in pair.split(":"))
            struct.pack_into("<H", program, hi, new + 0x8000 >> 16)
            struct.pack_into("<H", program, lo, new & 0xFFFF)


def check_references(program, rows, moved):
    """Two strings can share a `lui`: after the moves every string must still be found where it stands."""
    for e in rows:
        for pair in e["code"]:
            hi, lo = (struct.unpack_from("<H", program, arc.off(int(x, 16)))[0] for x in pair.split(":"))
            at = (hi << 16) + (lo ^ 0x8000) - 0x8000
            if at != int(e["id"], 16) and not engine.PAYLOAD_AT <= at < engine.PAYLOAD_AT + len(moved.block):
                raise ValueError(f"{e['id']}: the code at {pair} reads {at:08X}")


def room(e):
    return ROOM.get(e["id"]) or ROOM.get(e["kind"])


def grown_text(e, text, long_texts):
    """A program string for the whole window, for a new place."""
    r = room(e)
    if r.fixed:
        return entext.field(text, r.cells, long_texts=long_texts)
    parts = wrapped(text, r.cells) if e["kind"] in PROSE else text.split("[nl]")
    if len(parts) > r.lines:
        raise ValueError(f"{e['id']}: {len(parts)} lines, the window has {r.lines}")
    if len(parts) == 1 and entext.width(text) <= r.cells * entext.CELL and not entext.fits(text, r.cells):
        return entext.field(text, r.cells, long_texts=long_texts)  # narrow letters: more of them than bytes
    return PLAIN["nl"].join(entext.line(x, PLAIN, r.cells) for x in parts)


def put_title(program, e, text, moved):
    """Part of a memory card title. The console's own card screen shows it, so it stays full-width Shift-JIS.

    The game copies the first part with a fixed size and appends the second part and, for a game file, two digits.
    """
    raw = "".join("\u3000" if ch == " " else chr(ord(ch) + 0xFEE0) for ch in text).encode("cp932")
    old = len(gk.encode(e["jp"]))
    if old == 2 * TITLE_START and e["jp"].startswith("ゲートキーパーズ"):
        if len(raw) != old:
            raise ValueError(f"{e['id']}: the first part of a card title has {TITLE_START} characters: {text!r}")
        at = arc.off(int(e["id"], 16))
        program[at:at + old] = raw
    elif len(raw) // 2 > TITLE_MOST - TITLE_START - 2:
        raise ValueError(f"{e['id']}: {len(text)} characters, there is room for {TITLE_MOST - TITLE_START - 2}: {text!r}")
    else:
        moved.add(program, e, raw + b"\0\0")


def cells(e):
    """Cells a line of this program string has in its narrowest window."""
    if e["kind"] == "technique":  # the status page shows six; the seven-letter ones are weapons, which it shows elsewhere
        return 6 if len(e["jp"].replace("\u3000", "")) < 7 else 10
    if room(e):
        return room(e).cells
    return max(len(gk.encode(x)) // 2 for x in e["jp"].split("[nl]"))


def limit(e):
    """Pixels a line of this entry can have; for a card title full-width characters. A text of several fields: the
    narrowest. tools/boxcheck.py compares it with the measured boxes of docs/boxes.tsv."""
    if e["kind"] in BOXES:
        return BOXES[e["kind"]].pairs * entext.CELL
    if e["kind"] == TITLE:
        return TITLE_MOST - TITLE_START - 2
    if e["kind"] == "picture title":
        return 118  # the row of the album's list ends before its thirteen cells do
    return min((n for n in FIELDS.get(e["id"], ()) if n > 0), default=cells(e)) * entext.CELL


def put_program_text(program, e, text, long_texts, moved):
    old = len(gk.encode(e["jp"]))
    grow = room(e)
    if e["kind"] == "technique" and entext.width(text) > cells(e) * entext.CELL:
        raise ValueError(f"{e['id']}: {entext.width(text)} pixels, the status page has {cells(e) * entext.CELL}: {text!r}")
    if e["kind"] in PROSE:
        grown_text(e, text, long_texts)  # refuses too many lines
        raw = PLAIN["nl"].join(entext.line(x, PLAIN, grow.cells, True) for x in wrapped(text, grow.cells)) + b"||"
        if len(raw) <= old + 2:
            at = arc.off(int(e["id"], 16))
            program[at:at + len(raw)] = raw
            return
    try:
        if e["kind"] in ALWAYS_MOVED or e["kind"] in PROSE or grow and grow.fixed:
            raise ValueError("another size than the Japanese")
        if e["kind"] == "technique" and e["jp"].startswith("\u3000"):  # centred in the banner, as it was; the list and
            raw = entext.field(text, old // 2, True, long_texts)       # the status page start at the left (F_LEFT)
        else:
            raw = program_text(e, text, long_texts)
    except ValueError:
        if not grow:
            raise
        moved.add(program, e, grown_text(e, text, long_texts))
        return
    if len(raw) != old:
        raise ValueError(f"{len(raw)} bytes for {old}")
    at = arc.off(int(e["id"], 16))
    program[at:at + old] = raw


def program_text(e, text, long_texts):
    """A program string in the place of the Japanese one: the same number of pairs, fields and line breaks."""
    size = [len(gk.encode(x)) // 2 for x in e["jp"].split("[nl]")]
    if e["id"] in FIELDS:
        parts, cells = text.split("|"), FIELDS[e["id"]]
        if len(parts) != sum(n > 0 for n in cells):
            raise ValueError(f"{e['id']}: {len(parts)} fields, not {sum(n > 0 for n in cells)}")
        parts = iter(parts)
        return b"".join(entext.field(next(parts) if n > 0 else "", abs(n), long_texts=long_texts) for n in cells)
    parts = text.split("[nl]")
    if len(parts) != len(size):
        raise ValueError(f"{e['id']}: {len(parts)} lines, not {len(size)}")
    if len(size) == 1:
        return entext.field(text, size[0], long_texts=long_texts)
    # the lines share the bytes of the Japanese: each takes the cells it needs, the last one the rest
    total, out = sum(size), []
    for k, x in enumerate(parts):
        need = max(1, -(-entext.width(x) // entext.CELL))
        n = total - sum(len(y) // 2 for y in out) if k == len(parts) - 1 else need
        if n < need:
            raise ValueError(f"{e['id']}: the lines need {sum(len(y) // 2 for y in out) + need} cells, there are {total}")
        out.append(entext.field(x, n, long_texts=long_texts))
    return PLAIN["nl"].join(out)


def option(d, rows, texts, long_texts):
    spots = gk.option_strings(d)
    return gk.option_insert(d, {int(e["id"][5:], 16): entext.field(texts[e["id"]], len(spots[int(e["id"][5:], 16)][1]) // 2,
                                                                  long_texts=long_texts) for e in rows if e["id"] in texts})


def marker_program(e):
    if e["id"] in FIELDS:
        return "|".join(filler("abcdefghijklmn"[k], n)[:2 * n - 1] for k, n in enumerate(FIELDS[e["id"]]) if n > 0)
    parts = e["jp"].split("[nl]")
    n = cells(e)
    return "[nl]".join(filler(e["id"][3:] if k == 0 else f"line {k + 1}", n) if n > 2 else e["id"][-3:]
                       for k in range(len(parts)))


def english(rows, make):
    """{id: English} of the entries that have some; make(entry) in a marker build."""
    return {e["id"]: make(e) if make else e["en"] for e in rows if make or e.get("en")}


def messages(marker_build):
    """{scene: {id: English, broken into lines}} of the message boxes of story and battle; objectives have a window."""
    def shown(e):
        text = marker(e) if marker_build else e["en"]
        return text if e["kind"] == "choice" else "[nl]".join(wrapped(text, BOXES[e["kind"]].pairs))

    return {Path(p).stem: {e["id"]: shown(e) for e in rows if not BOXES[e["kind"]].fixed and e["kind"] != "objective"
                           and (marker_build or e.get("en"))}
            for p, rows in script().items() if p.startswith(("story/", "battle/"))}


def edits(marker_build=False):
    exe, main, ents = arc.load()
    table = scn.decoder_table(exe)
    long_texts, moved, new, problems = entext.Long(), Moved(), {}, []
    files = script()

    def attempt(what, make):
        try:
            return make()
        except ValueError as x:
            problems.append(f"{what}: {x}")

    program = bytearray(exe)
    names = {SURNAME: entext.NAMES["family"], GIVEN_NAME: entext.NAMES["given"]}
    for e in files["program.json"]:
        if e["id"] in ENGINE_TEXT:
            continue
        if e["id"] in names:
            names[e["id"]] = e.get("en") or names[e["id"]]
            at = arc.off(int(e["id"], 16))
            program[at:at + 10] = single(names[e["id"]], 5)
            continue
        if e["kind"] == TITLE:
            if e.get("en"):
                attempt(e["id"], lambda e=e: put_title(program, e, e["en"], moved))
            continue
        text = marker_program(e) if marker_build else e.get("en")
        if not text and (e["kind"] in ALWAYS_MOVED or room(e) and room(e).fixed):
            text = "?"  # not translated yet
        if text:
            attempt(e["id"], lambda e=e, text=text: put_program_text(program, e, text, long_texts, moved))
    attempt("references", lambda: check_references(program, files["program.json"], moved))
    for g, i, _, s, n in ents:
        d = arc.payload(main, s, n) if g in (14, 35) or (g, i) in ((20, 2), (0, 9), (0, 10)) else None
        if g == 0 and d:
            out = name_grid(d)
        elif g == 35:
            rows = files[f"story/story_{i + 1:02d}.json"]
            out = attempt(f"story {i + 1}", lambda: story(d, table, rows, english(rows, marker if marker_build else None)))
        elif g == 14:
            rows = files.get(f"battle/battle_{i:02d}.json", [])
            out = attempt(f"battle {i}", lambda: battle(i, d, rows, english(rows, marker if marker_build else None), long_texts))
        elif d is not None:
            make = (lambda e: filler(e["id"][3:], len(gk.encode(e["jp"])) // 2)) if marker_build else None
            out = attempt("option mode", lambda: option(d, files["option.json"], english(files["option.json"], make), long_texts))
            if out and not marker_build:
                out = gfx.groups()["option"].sung_parts(out)
        else:
            continue
        if out is not None and out != d:
            new[g, i] = out
    spoken = subs.files()
    program, system = engine.install(bytes(program), long_texts, bytes(moved.block),
                                     entext.stored_name(names[GIVEN_NAME], names[SURNAME]),
                                     arc.extra_index(spoken, len(subs.ORDER)),
                                     b"".join(entext.field(x, 8) for x in ONE_PROMPT.split("|")))
    return program, {**new, **system, **{(arc.EXTRA, k): d for k, d in spoken.items()}}, problems
