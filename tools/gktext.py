"""The game's text: codec, and for each kind of file where its strings are and how to put them back.

Formats: docs/re/text.md and docs/re/script.md. The script/ files are written by tools/extract.py with these functions.
decode(raw, codes) gives readable text, encode(text, codes) the same bytes again. In the text:
    [nl] new line      [family] [given] the player's names      [opt] between the options of a choice
    [w0]-[w7] a battle counter, drawn as a number                [XX] a byte that is none of these
End marks (00 or ||) are not part of the text.
"""
import re
import struct
from collections import namedtuple

import arc
import scn

STORY = {b"\xb1\xb1": "nl", b"\xb2\xb2": "family", b"\xb3\xb3": "given"}
CHOICE = {b"\xb1\xb1": "opt"}
PLAIN = {b"__": "nl", b"$$": "family", **{b"w%d" % n: f"w{n}" for n in range(8)}}  # battles and program
CODES = {0xB1: STORY, 0xB4: CHOICE}  # story opcodes that hold text
MARK = b"||"


# ---- codec ----

def decode(raw, codes=PLAIN):
    out = []
    for i in range(0, len(raw), 2):  # the game reads two bytes at a time
        pair = raw[i:i + 2]
        if pair in codes:
            out.append(f"[{codes[pair]}]")
            continue
        try:
            char = pair.decode("cp932") if len(pair) == 2 and pair[0] > 0x80 else ""
        except UnicodeDecodeError:
            char = ""
        out.append(char if len(char) == 1 and char.encode("cp932") == pair else "".join(f"[{b:02X}]" for b in pair))
    return "".join(out)


def encode(text, codes=PLAIN):
    back, out = {name: pair for pair, name in codes.items()}, bytearray()
    for name, char in re.findall(r"\[([^\]]*)\]|(.)", text, re.S):
        if char:
            pair = char.encode("cp932")
            if len(pair) != 2:
                raise ValueError(f"{char!r} is not a two-byte character: {text!r}")
            out += pair
        elif name in back:
            out += back[name]
        elif re.fullmatch("[0-9A-F]{2}", name):
            out.append(int(name, 16))
        else:
            raise ValueError(f"unknown code [{name}] in {text!r}")
    return bytes(out)


# ---- story scripts (group 35) ----

def story_strings(d, table):
    """[(offset of the instruction, opcode, raw text, speaker number or None)]"""
    out, who = [], None
    for p, op, a in scn.decode(d, table)[0]:
        if op == 0x9E:
            who = a[0]
        elif op in CODES:
            out.append((p, op, a, who if op == 0xB1 else None))
    return out


def story_insert(d, table, new):
    """The script with the texts `new` {offset: raw text}, every jump address written again.

    File 3 has a BC whose parser stalls on the low byte of its first address (docs/re/script.md, Traps). If that byte
    becomes one the parser knows, a 00 (it does nothing) goes in front of the target to move it by one.
    """
    ins, end = scn.decode(d, table)
    unknown = set(new) - {p for p, op, _ in ins if op in CODES}
    if unknown:
        raise ValueError(f"no text at {sorted(map(hex, unknown))}")
    if any(0 in raw for raw in new.values()):
        raise ValueError("a 00 inside a text ends it")
    pads = {}
    while True:
        at, q = {}, 0
        for p, op, a in ins:
            q += pads.get(p, 0)
            at[p] = q
            q += 1 + len(new.get(p, a))
            if table[op] == "str":  # its 00 is a legal target too
                at[p + 1 + len(a)] = q
                q += 1
        out, bad = bytearray(), None
        for p, op, a in ins:
            args = bytearray(new.get(p, a))
            spots = scn.targets(op, a)
            for o in spots:
                old, = struct.unpack_from("<H", a, o)
                if at[old] > 0xFFFF:
                    raise ValueError(f"the script passes 64 KB: jump at {p:#x} to {at[old]:#x}")
                struct.pack_into("<H", args, o, at[old])
            if spots and not same_targets(op, args, spots):
                bad = struct.unpack_from("<H", a, spots[0])[0]
            out += bytes(pads.get(p, 0)) + bytes((op,)) + args + (b"\0" if table[op] == "str" else b"")
        if bad is None:
            return bytes(out) + d[end:]
        pads[bad] = pads.get(bad, 0) + 1


def same_targets(op, args, spots):
    try:
        return scn.targets(op, args) == spots
    except (ValueError, IndexError):
        return False


# ---- battle scripts (group 14) ----

Line = namedtuple("Line", "kind n start raw speaker")  # kind: attack, unit, talk, retreat, objective


def battle_strings(d):
    """Every string the loader (8003053C) reads, in its order: attack names up to ||, the units, then talk lines.

    It finds a number at the next ASCII digit and a string at the next double quote, so whatever stands between them
    (Japanese notes, full-width line numbers) is skipped. Raises if a quoted string would be left over or read as another kind.
    """
    quoted = [(m.start() + 1, m[1]) for m in re.finditer(rb'"([^"]*)"', d)]
    head = [int(x) for x in re.findall(rb"\d+", d[:quoted[0][0]])]
    units = head[1 + 4 * head[0]]
    marks = [k for k, (_, raw) in enumerate(quoted) if raw == MARK]
    if len(marks) != 1 or d.count(b'"') != 2 * len(quoted):
        raise ValueError(f"{len(marks)} end marks, {d.count(bytes((34,)))} quotes")
    first = marks[0] + 1
    out = [Line("attack", k, p, raw, None) for k, (p, raw) in enumerate(quoted[:first - 1])]
    out += [Line("unit", k, p, raw, None) for k, (p, raw) in enumerate(quoted[first:first + units])]
    kind, talk = "talk", quoted[first + units:]
    for k, (p, raw) in enumerate(talk):
        before = quoted[first + units + k - 1]
        between = d[before[0] + len(before[1]) + 1:p]
        numbers = [int(x) for x in re.findall(rb"\d+", between)]
        if (k and len(numbers) != 2) or 255 in numbers[-2:-1]:
            raise ValueError(f"line {k}: numbers {numbers} before the text")
        note = between.decode("cp932", "replace")
        kind = "objective" if "作戦" in note and k else "retreat" if "撤退" in note and k else kind
        out.append(Line(kind, k, p, raw, numbers[-2]))
    after = re.search(rb"\d+", d[talk[-1][0] + len(talk[-1][1]) + 1:])
    if after[0] != b"255":
        raise ValueError(f"the talk list ends with {after[0]}, not 255")
    return out


def battle_id(battle, line):
    """2BB0III talk (the viewer's id), 2BB1III attack name, 2BB2III unit name."""
    return f"2{battle:02X}{ {'attack': 1, 'unit': 2}.get(line.kind, 0)}{line.n:03X}"


def battle_insert(d, new):
    """The script with the texts `new` {start: raw text}."""
    spots = {x.start: x.raw for x in battle_strings(d)}
    out, pos = bytearray(), 0
    for p in sorted(new):
        raw = new[p]
        if p not in spots or len(raw) % 2 or b'"' in raw:
            raise ValueError(f"{p:#x}: the loader reads whole pairs up to the next quote: {raw!r}")
        out += d[pos:p] + raw
        pos = p + len(spots[p])
    return bytes(out) + d[pos:]


# ---- program (SLPS_022.46) ----

RANGES = (0x80010000, 0x800168A0), (0x800CD4C8, 0x800CD8D0)
TECHNIQUES, TECH_RECORDS, TECH_CELLS, CELL = 0x80012424, 17, 8, 20  # pointer table; 8 cells of 20 bytes, no end mark
FILE_NUMBERS, FILE_COUNT, FILE_STEP = 0x80016158, 15, 21            # numbers of the card's files, 21 bytes apart

# First address of each run of strings that share a screen; boxes are measured per group in phase 5.
GROUPS = [
    (0x80010000, "unit name"), (0x800100EC, "technique help"), (0x80011064, "weapon"), (0x80011940, "technique"),
    (0x80012498, "default name"), (0x80013284, "talk name"), (0x80013438, "status page"), (0x800134A4, "turn menu"),
    (0x800134E0, "end of phase"), (0x80013534, "command"), (0x800135B8, "command help"), (0x80013A88, "battle banner"),
    (0x80013C34, "sortie prompt"), (0x80014A4C, "story prompt"), (0x80014A68, "date"), (0x80014A74, "place"),
    (0x80014D04, "speaker"), (0x80015B04, "default name"), (0x80015B24, "name entry prompt"), (0x80016130, "save title"),
    (0x80016768, "option"), (0x800CD4C8, "unit name"), (0x800CD4D8, "gate"), (0x800CD520, "weapon"),
    (0x800CD574, "status page"), (0x800CD58C, "command"), (0x800CD8AC, "story prompt"), (0x800CD8C0, "speaker"),
]


def group(address):
    return next(name for start, name in reversed(GROUPS) if start <= address)


def glyphs(main, entries):
    """The two-byte codes that have a glyph (archive 0/2)."""
    raw = archive_file(main, entries, 0, 2).replace(b"\r\n", b"")
    return {raw[i:i + 2] for i in range(0, 21 * 23 * 4 * 2, 2)} | {b"\x81\x40"}


def archive_file(main, entries, g, i):
    return next(arc.payload(main, s, n) for a, b, _, s, n in entries if (a, b) == (g, i))


def program_strings(exe, known):
    """{address: raw text} of every string in RANGES, blanks included: runs of known characters that start on a multiple
    of four and end in || or 00, the cells of the technique records, and the card's file numbers."""
    out = {}
    for r in struct.unpack_from(f"<{TECH_RECORDS}I", exe, arc.off(TECHNIQUES)):
        for a in range(r, r + TECH_CELLS * CELL, CELL):
            out[a] = exe[arc.off(a):arc.off(a) + CELL]
    for a in range(FILE_NUMBERS, FILE_NUMBERS + FILE_COUNT * FILE_STEP, FILE_STEP):
        out[a] = exe[arc.off(a):arc.off(a) + 4]
    skip = set()
    for a, raw in out.items():
        skip.update(range(a, a + len(raw)))
    for lo, hi in RANGES:
        a = lo
        while a < hi:
            o = e = arc.off(a)
            while a not in skip and (exe[e:e + 2] in known or exe[e:e + 2] in PLAIN):
                e += 2
            raw = exe[o:e]
            if any(raw[k:k + 2] in known for k in range(0, len(raw), 2)) and (exe[e:e + 2] == MARK or not exe[e]):
                out[a] = raw
                a += (len(raw) + 5) // 4 * 4 if exe[e:e + 2] == MARK else (len(raw) + 4) // 4 * 4
            else:
                a += 4
    return dict(sorted(out.items()))


def references(exe, wanted):
    """{address: ([addresses of pointer words], [(lui, low half) instruction pairs])} for the addresses in `wanted`."""
    out = {a: ([], []) for a in wanted}
    words = struct.unpack_from(f"<{(len(exe) - arc.HEAD) // 4}I", exe, arc.HEAD)
    high, clear = {}, 0  # register -> (value, address of its lui); a call clears the registers it may change
    for k, w in enumerate(words):
        at = arc.BASE + 4 * k
        if w in out:
            out[w][0].append(at)
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if op == 0x0F:
            high[rt] = imm << 16, at
        elif op == 9 or 0x20 <= op <= 0x26:
            if rs in high:
                value, lui = high[rs]
                a = value + imm - (imm >> 15 << 16)
                if a in out:
                    out[a][1].append((lui, at))
            high.pop(rt, None)
        elif op == 0:
            high.pop(w >> 11 & 31, None)
        elif 8 <= op < 0x0F:
            high.pop(rt, None)
        if clear and at == clear:
            high = {r: v for r, v in high.items() if 16 <= r <= 23 or r == 30}
            clear = 0
        if op == 3 or (op == 0 and w & 63 == 9):
            clear = at + 4  # the delay slot still belongs to the caller
        if w == 0x03E00008:
            clear = at + 4
    return out


# ---- option mode (archive 20/2) ----

TITLES = 0xD5C  # to the end of the file: rows of text, ||, CR LF; a CR LF between the tables
TITLE_TABLES = [("disc message", 3, 24), ("movie title", 26, 26), ("picture title", 70, 26), ("album name", 9, 20),
                ("chapter title", 29, 26)]  # rows and bytes of text a row: 80088534 copies exactly this many


def option_strings(d):
    """{offset: (kind, raw text)}, read like 80088534 does."""
    out, p = {}, TITLES
    for kind, rows, size in TITLE_TABLES:
        if out:
            if d[p:p + 2] != b"\r\n":
                raise ValueError(f"no blank line at {p:#x}")
            p += 2
        for _ in range(rows):
            if d[p + size:p + size + 4] != MARK + b"\r\n":
                raise ValueError(f"{p:#x}: a {kind} is {size} bytes, then || and CR LF")
            out[p] = kind, d[p:p + size]
            p += size + 4
    if p != len(d):
        raise ValueError(f"{len(d) - p} bytes after the titles")
    return out


def option_insert(d, new):
    """The file with the titles `new` {offset: raw text}; each keeps its length."""
    out, spots = bytearray(d), option_strings(d)
    for p, raw in new.items():
        if len(raw) != len(spots[p][1]):
            raise ValueError(f"{p:#x}: {len(raw)} bytes, the row has {len(spots[p][1])}")
        out[p:p + len(raw)] = raw
    return bytes(out)
