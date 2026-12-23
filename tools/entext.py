"""English text: letters, widths in pixels, and the bytes that asm/text.asm draws. Formats: docs/re/font-engine.md.

One byte is one letter. The game reads text in pairs of bytes and draws one 12-pixel cell a pair, so a line of n pairs
shows at most 12 n pixels: line() adds filler until the pairs cover the letters, and uses the codes for letter pairs when
a line would need more pairs than it may have.
"""
import functools
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LETTERS = ROOT / "fonts" / "gk_letters.txt"
CELL = 12          # pixels a pair of bytes shows
PAD, FILL, SKIP = 0x01, 0x7F, 0x06  # end of a line's text; nothing, no width; move on by the next byte's pixels
LONG = range(2, 6)  # first byte of a reference to the list of long texts; the second: from 80 on it would look like a
LONG_SECOND = [c for c in range(0x20, 0x7F) if c not in (0x22, 0x5F, 0x7C)]  # character; a " ends a battle text
# Characters without a key of their own, or whose byte means something to the game (" ends a battle text).
SPECIAL = {'"': 0x60, "<circle>": ord("#"), "<note>": ord("@"), "<triangle>": ord("["), "<square>": ord("]"),
           "<cross>": 0x5C, "<heart>": ord("^"), "<deg>": ord("{"), "<sp>": 0x20}
SYMBOLS = {"○": "<circle>", "♪": "<note>", "△": "<triangle>", "□": "<square>", "×": "<cross>", "♥": "<heart>",
           "°": "<deg>"}
PLAIN = {"“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "–": "-", "—": "--"}
# Letter pairs, codes 08-1F without 0A and 0D (the battle scripts are text files with line ends).
PAIR_CODES = [c for c in range(0x08, 0x20) if c not in (0x0A, 0x0D)]
PAIRS = ["the", "ing", "you", "and", "th", "er", "in", "on", "re", "ou", "at", "to", "ll", "en", "es", "ha", "is", "or",
         "st", "ar", "ve", "le"]
NAMES = {"family": "Ukiya", "given": "Shun"}  # the default; the player can enter five letters for each
NAME_MARK = 0x07                  # around a name in memory: becomes a space between given name and surname
NAME_BYTES, NAME_PIXELS = 6, 30   # room to keep for [family] and [given]: any five letters but M and W fit


@functools.cache
def font():
    """{byte: (advance, [11 rows, bit 0 = left pixel])}"""
    out, names, rows = {}, None, []
    for ln in LETTERS.read_text(encoding="utf-8").split("\n") + ["= "]:
        if ln.startswith("= "):
            if names:
                if len(rows) != 11:
                    raise ValueError(f"{names}: {len(rows)} rows")
                for k, name in enumerate(names):
                    ink = [r[k] for r in rows]
                    if len({len(x) for x in ink}) != 1 or len(ink[0]) > 8:
                        raise ValueError(f"{name}: rows of {sorted({len(x) for x in ink})} pixels")
                    code = SPECIAL.get(name) or ord(name)
                    if code in out:
                        raise ValueError(f"{name} is drawn twice")
                    out[code] = len(ink[0]) + 1, [sum(1 << x for x, c in enumerate(r) if c == "#") for r in ink]
            names, rows = ln[2:].split(), []
        elif ln and names:
            cells = ln.split()
            if len(cells) != len(names):
                raise ValueError(f"{len(cells)} glyphs for {names}: {ln}")
            rows.append(cells)
    return out


@functools.cache
def _code(ch):
    """The byte of one letter, None if the font has none."""
    code = SPECIAL.get(SYMBOLS.get(ch, ch)) or (ord(ch) if ord(ch) < 0x7F else 0)
    return None if code not in font() or ch in "#@[]\\^{`" else code


@functools.cache  # the line breaker asks for the same words again and again
def codes(text):
    """The bytes of plain English text, without letter pairs."""
    for a, b in PLAIN.items():
        text = text.replace(a, b)
    out = [_code(ch) for ch in text]
    if None in out:
        raise ValueError(f"no letter for {text[out.index(None)]!r} in {text!r}")
    return bytes(out)


def pieces(text):
    """[(code name or None, plain text)]"""
    out = []
    for name, plain in re.findall(r"\[([a-z]\w*)\]|([^\[]+)", text):
        out.append((name or None, plain))
    return out


def stored_name(given, family):
    """(the player's name as the game keeps it: 16 bytes, pairs of its first part). The same as store_name in asm/text.asm."""
    first, rest = codes(given) + bytes((NAME_MARK,)), bytes((NAME_MARK,)) + codes(family)
    if max(len(first), len(rest)) > NAME_BYTES:
        raise ValueError(f"a name has at most {NAME_BYTES - 1} letters: {given!r}, {family!r}")
    first, rest = (x + bytes((FILL,)) * (len(x) % 2) for x in (first, rest))
    return (first + rest + b"||").ljust(16, b"\0"), len(first) // 2


@functools.cache
def width(text):
    """Pixels from the first letter's left edge to the last one's right edge."""
    w = 0
    for name, plain in pieces(text):
        if name in NAMES:
            w += NAME_PIXELS
            continue
        if name and re.fullmatch("w[0-7]", name):
            plain = "88"
        w += sum(font()[c][0] for c in codes(plain))
    return max(0, w - 1)


@functools.cache
def _pair_table():
    return [(codes(p), bytes((c,))) for p, c in zip(PAIRS, PAIR_CODES)]


@functools.cache
def squeeze(raw):
    """The same letters in the fewest bytes, with the codes for letter pairs."""
    best = [(0, b"")]
    for i in range(1, len(raw) + 1):
        options = [(best[i - 1][0] + 1, best[i - 1][1] + raw[i - 1:i])]
        for letters, code in _pair_table():
            if raw.endswith(letters, 0, i):
                n, done = best[i - len(letters)]
                options.append((n + 1, done + code))
        best.append(min(options, key=lambda x: x[0]))
    return best[-1][1]


@functools.cache
def fits(text, cells):
    """One line of prose in a box of `cells` cells: its pixels, and its bytes with the codes for letter pairs."""
    if width(text) > cells * CELL:
        return False
    try:
        line(text, dict.fromkeys(NAMES, b"\0\0") | {f"w{n}": b"\0\0" for n in range(8)}, cells)
    except ValueError:
        return False
    return True


def wrap(text, cells):
    """Break a sentence into the fewest lines that fit, as even as they can be. A word that is too long stays alone."""
    words = text.split(" ")
    best = [(0, 0, 0)]  # up to word i: lines, sum of the squares of the empty pixels, where the last line starts
    for i in range(1, len(words) + 1):
        options = []
        for k in range(i - 1, -1, -1):
            part = " ".join(words[k:i])
            if k < i - 1 and width(part) > cells * CELL:
                break
            if k == i - 1 or fits(part, cells):
                options.append((best[k][0] + 1, best[k][1] + max(0, cells * CELL - width(part)) ** 2, k))
        best.append(min(options))
    out, i = [], len(words)
    while i:
        k = best[i][2]
        out.insert(0, " ".join(words[k:i]))
        i = k
    return out


def line(text, table, most=None, tight=False):
    """One line of text as bytes, an even number of them. `table` = {code name: its two bytes}; `most` = pairs allowed;
    `tight` = the fewest bytes, with the codes for letter pairs.

    Raises ValueError when the line can't be shown in `most` pairs.
    """
    need = math.ceil(width(text) / CELL)

    def build(pack):
        out = bytearray()
        shown = 0  # bytes once the names are written out
        for name, plain in pieces(text):
            if name:
                if len(out) % 2:
                    out.append(FILL)
                    shown += 1
                out += table[name]
                shown += NAME_BYTES if name in NAMES else 2
            else:
                raw = pack(codes(plain))
                out += raw
                shown += len(raw)
        extra = shown % 2
        while (shown + extra) // 2 < need:
            extra += 2
        return bytes(out) + bytes((PAD,)) * extra, (shown + extra) // 2

    raw, n = build(squeeze if tight else bytes)
    if most is not None and n > most:
        raw, n = build(squeeze)
        if n > most:
            raise ValueError(f"{n} pairs, {width(text)} pixels; the line has {most} pairs: {text!r}")
    return raw


def field(text, pairs, center=False, long_texts=None):
    """Text for a field of a fixed number of pairs. What can't be written in so few bytes goes to `long_texts` (a Long)."""
    room = pairs * CELL
    if width(text) > room:
        raise ValueError(f"{width(text)} pixels, the field has {room}: {text!r}")
    lead = bytes((SKIP, (room - width(text)) // 2)) if center and room - width(text) > 1 else b""
    if lead and lead[1] in (0x0A, 0x0D, 0x22, 0x5F, 0x7C):  # bytes the game looks for
        lead = bytes((SKIP, lead[1] - 1))
    for pack in (bytes, squeeze):
        raw = lead + pack(codes(text))
        if len(raw) < pairs * 2:  # one byte of padding at least: it keeps the next field apart
            return raw.ljust(pairs * 2, bytes((PAD,)))
    if long_texts is None:
        raise ValueError(f"{len(raw)} bytes, the field has {pairs * 2 - 1}: {text!r}")
    return long_texts.ref(raw).ljust(pairs * 2, bytes((PAD,)))


class Long:
    """Texts that stand in the payload; a string in the game only holds a two-byte reference."""

    def __init__(self):
        self.texts = []

    def ref(self, raw):
        if raw not in self.texts:
            self.texts.append(raw)
        n = self.texts.index(raw)
        first, second = divmod(n, len(LONG_SECOND))
        if first >= len(LONG):
            raise ValueError("too many long texts")
        return bytes((LONG[0] + first, LONG_SECOND[second]))

    def binary(self):
        """Offsets (u16, from the start of the list) by (first - 2) << 8 | second, then the texts."""
        size = 2 * 256 * len(LONG) if self.texts else 0
        table, body = bytearray(size), bytearray()
        for n, raw in enumerate(self.texts):
            first, second = divmod(n, len(LONG_SECOND))
            at = 2 * (first << 8 | LONG_SECOND[second])
            table[at:at + 2] = (size + len(body)).to_bytes(2, "little")
            body += raw + b"\0"
        return bytes(table + body)


def letters_binary():
    """12 bytes for each byte value 20-7E: advance, 11 rows."""
    blank = 0, [0] * 11
    return b"".join(bytes((font().get(c, blank)[0], *font().get(c, blank)[1])) for c in range(0x20, 0x7F))


def pairs_binary():
    """Four bytes for each code 08-1F."""
    table = dict(zip(PAIR_CODES, PAIRS))
    return b"".join(codes(table.get(c, "")).ljust(4, b"\0") for c in range(0x08, 0x20))
